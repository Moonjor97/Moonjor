// UI end-to-end test.  Usage:  python tests/e2e/server.py &  node tests/e2e/ui.test.js
// Needs Playwright (npm i -D playwright). Set NETWORK=0 to skip real-YouTube steps.
const { chromium } = require("playwright");
const assert = require("assert");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { execSync } = require("child_process");
const URL = process.env.MOONJOR_URL || "http://127.0.0.1:8798";
const NET = process.env.NETWORK !== "0";
const SHOTS = process.env.SHOTS;

(async () => {
  const browser = await chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required"] });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const step = async (name, fn) => { process.stdout.write(`• ${name} … `); await fn(); console.log("ok"); };
  const shot = async (n) => SHOTS && page.screenshot({ path: `${SHOTS}/${n}.png` });
  const api = (p, o) => page.evaluate(([p, o]) => fetch(p, o).then((r) => r.json()), [p, o]);

  await step("premier lancement guidé", async () => {
    await page.goto(URL);
    await page.waitForSelector(".modal-card.onboard");
    await shot("e2e-onboard-1");
    await page.click('[data-ob="next"]');                       // → dossier + format
    const dir = await page.locator("#ob-dir").inputValue();
    await page.fill("#ob-dir", "dossier-relatif");
    await page.click('[data-obf="flac"]');
    await page.click('[data-ob="next"]');
    await page.waitForSelector(".toast.bad");                  // refused, stays on this step
    assert.ok(await page.locator("#ob-dir").isVisible());
    await page.fill("#ob-dir", dir);
    await page.click('[data-obf="mp3"]');
    await shot("e2e-onboard-2");
    await page.click('[data-ob="next"]');                       // → extension
    await page.waitForSelector('[data-ob="ext"]');
    await page.click('[data-ob="next"]');                       // → astuces
    await page.click('[data-ob="next"]');                       // C'est parti
    await page.waitForFunction(() => document.getElementById("modal").hidden);
    const s = await api("/api/settings");
    assert.deepEqual([s.onboarded, s.format, s.output_dir], [true, "mp3", dir]);
    await page.reload();
    await page.waitForSelector(".feature");
    assert.equal(await page.locator("#modal").isHidden(), true, "shown only once");
  });

  await step("page d'accueil", async () => {
    await page.waitForSelector(".feature");
    assert.equal(await page.locator(".segmented button.active").innerText(), "MP3");
  });

  await step("raccourci / met le focus sur la recherche", async () => {
    await page.click("h1"); await page.keyboard.press("/");
    assert.equal(await page.evaluate(() => document.activeElement.id), "omni");
  });

  await step("changement de format et qualité", async () => {
    await page.click('#fmt-seg [data-f="flac"]');
    assert.ok(await page.locator("#quality-sel").isDisabled());
    await page.click('#fmt-seg [data-f="mp4"]');
    assert.equal(await page.locator("#quality-sel").inputValue(), "2160");
    await page.click('#fmt-seg [data-f="mp3"]');
    await page.selectOption("#quality-sel", "256");
    assert.equal((await api("/api/settings")).quality, "256");
  });

  await step("options avancées persistées", async () => {
    await page.click("#adv-toggle");
    await page.locator('.switch:has([data-opt="normalize"])').click();
    assert.equal((await api("/api/settings")).normalize, true);
    await page.locator('.switch:has([data-opt="normalize"])').click();
    await page.click("#adv-toggle");
  });

  if (NET) await step("vraie recherche YouTube", async () => {
    await page.fill("#omni", "daft punk around the world");
    await page.press("#omni", "Enter");
    await page.waitForSelector(".card-v", { timeout: 30000 });
    assert.ok(await page.locator(".card-v").count() >= 10);
    await page.waitForFunction(() => [...document.querySelectorAll(".card-v img")].slice(0, 4).every((i) => i.complete && i.naturalWidth > 0), null, { timeout: 15000 });
    assert.ok(await page.locator("#view-home.compact").count(), "hero compacted");
    await shot("e2e-search");
  });

  if (NET) await step("vraie playlist : sélection et filtre", async () => {
    await page.fill("#omni", "https://www.youtube.com/playlist?list=PLFgquLnL59alCl_2TQvOiD5Vgm1hCaGSI");
    await page.press("#omni", "Enter");
    await page.waitForSelector(".trk", { timeout: 30000 });
    const n = await page.locator(".trk").count();
    assert.ok(n > 20);
    await page.click(".trk >> nth=0"); await page.click(".trk >> nth=1");
    assert.match(await page.locator("#pl-count").innerText(), new RegExp(`${n - 2} titres`));
    await page.click("#pl-all");
    assert.match(await page.locator("#pl-count").innerText(), new RegExp(`${n} titres`));
    await page.click("#pl-all");
    assert.equal(await page.locator("#pl-dl").isDisabled(), true);
    await page.fill("#pl-filter", "zzzzzz");
    assert.equal(await page.locator(".trk:visible").count(), 0);
    await shot("e2e-playlist");
  });

  await step("fiche d'un titre : tags, chapitre, téléchargement", async () => {
    await page.fill("#omni", "https://www.youtube.com/watch?v=e2eTrack000");
    assert.equal(await page.locator("#omni-go span").innerText(), "Analyser");
    await page.press("#omni", "Enter");
    await page.waitForSelector(".detail h3");
    assert.equal(await page.locator("#t-artist").getAttribute("placeholder"), "Daft Test");
    assert.equal(await page.locator("#t-title").getAttribute("placeholder"), "One More Time");
    await page.click('[data-ch="1"]');                      // chapter "Main" 10→30
    assert.match(await page.locator("#trim-lbl").innerText(), /0:10 → 0:30/);
    await page.fill("#t-album", "Discovery E2E");
    await shot("e2e-detail");
    await page.click('.detail [data-a="dl"]');
    await page.waitForSelector(".toast");
  });

  await step("file d'attente : titre découpé terminé", async () => {
    await page.keyboard.press("2");
    await page.waitForSelector(".job.done", { timeout: 90000 });
    await page.waitForSelector(".toast.ok", { timeout: 5000 });
    const jobs = await api("/api/jobs");
    assert.match(jobs[0].filepath, /Daft Test - Main\.mp3$/);      // chapter title used as track title
  });

  await step("progression en direct + annulation + réessai", async () => {
    await page.evaluate(() => fetch("/api/download", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ items: [{ url: "https://www.youtube.com/watch?v=e2eTrack001", title: "Nightcall" }], options: { format: "m4a" } }) }));
    await page.waitForSelector(".job.downloading [data-j=cancel]", { timeout: 20000 });
    await page.waitForFunction(() => /\d+%/.test(document.querySelector(".job.downloading .line")?.innerText || ""), null, { timeout: 20000 });
    assert.ok(await page.locator("#queue-badge").isVisible());
    assert.match(await page.locator("#ring-val").innerText(), /1/);
    await shot("e2e-queue");
    await page.click(".job.downloading [data-j=cancel]");
    await page.waitForSelector(".job.cancelled", { timeout: 20000 });
    await page.click('#queue-tabs [data-f="error"]');
    assert.equal(await page.locator(".job").count(), 1);
    await page.click(".job.cancelled [data-j=retry]");
    await page.click('#queue-tabs [data-f="all"]');
    await page.waitForFunction(() => document.querySelectorAll(".job.done").length === 2, null, { timeout: 90000 });
  });

  if (NET) await step("vrai téléchargement YouTube → message d'erreur clair", async () => {
    const r = await api("/api/search?q=me%20at%20the%20zoo&limit=1");
    await page.evaluate((it) => fetch("/api/download", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ items: [it], options: { format: "mp3" } }) }), r[0]);
    await page.waitForSelector(".job.error", { timeout: 60000 });
    const msg = await page.locator(".job.error .err").innerText();
    console.log(`\n    (YouTube a répondu : « ${msg} »)`);
    assert.ok(msg.length > 5 && !/Traceback/.test(msg));
  });

  await step("bibliothèque : pochette carrée et lecture", async () => {
    await page.keyboard.press("3");
    await page.waitForSelector(".lt");
    assert.equal(await page.locator(".lt").count(), 2);
    await page.waitForFunction(() => { const i = document.querySelector(".lt .cov img"); return i && i.complete && i.naturalWidth > 0; });
    const [w, h] = await page.locator(".lt .cov img").first().evaluate((i) => [i.naturalWidth, i.naturalHeight]);
    assert.equal(w, h, "cover is square");
    await page.click(".lt >> nth=0");
    await page.waitForFunction(() => !document.getElementById("audio").paused && document.getElementById("audio").currentTime > 0.5, null, { timeout: 10000 });
    assert.ok(await page.locator(".lt.playing").count());
    await page.keyboard.press("Space");
    assert.equal(await page.evaluate(() => document.getElementById("audio").paused), true);
    await page.click("#p-next");
    assert.match(await page.locator("#p-title").innerText(), /\S/);
    await page.click("#p-repeat"); await page.click("#p-shuffle");
    await page.fill("#lib-filter", "Nightcall");
    assert.equal(await page.locator(".lt").count(), 1);
    await page.fill("#lib-filter", "");
    await page.waitForTimeout(700);
    await shot("e2e-library");
    assert.ok(await page.locator(".lib-grid.list").count(), "list view by default");
    await page.click("#lib-view");
    assert.equal(await page.locator(".lib-grid.list").count(), 0, "grid view");
  });

  await step("paroles synchronisées dans le lecteur", async () => {
    await page.keyboard.press("Escape");
    await page.click("#lib-view");                       // back to the list
    await page.click(".lt >> nth=0");
    await page.keyboard.press("l");
    await page.waitForSelector(".ly-line");
    assert.ok(await page.locator(".ly-line").count() >= 10);
    await page.waitForSelector(".ly-line.now", { timeout: 8000 });
    await page.click(".ly-line >> nth=6");               // click a line → seek
    await page.waitForFunction(() => document.getElementById("audio").currentTime >= 11.5);
    await page.waitForFunction(() => document.querySelector(".ly-line.now")?.dataset.i >= "6");
    const jobs = await api("/api/jobs");
    assert.ok(jobs.some((j) => j.lyrics === "synced"), "job reports synced lyrics");
    await page.waitForTimeout(400);
    await shot("e2e-lyrics");
    await page.keyboard.press("l");
    assert.equal(await page.locator("#lyrics-panel").isHidden(), true);
  });

  await step("suppression d'un fichier", async () => {
    await page.click("[data-more] >> nth=0");
    await page.click('[data-x="del"]');
    await page.click('[data-r="1"]');
    await page.waitForFunction(() => document.querySelectorAll(".lt").length === 1);
    assert.equal((await api("/api/library")).length, 1);
  });

  await step("studio : import d'un fichier, aperçu A/B, remaster", async () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "moonjor-studio-"));
    const mp3 = path.join(dir, "Nora Test - Lumière.mp3");
    execSync(`ffmpeg -loglevel error -y -f lavfi -i "anoisesrc=d=25:c=pink:a=0.2" -af lowpass=f=11000 -ac 2 -c:a libmp3lame -b:a 128k -metadata title=Lumière -metadata artist="Nora Test" "${mp3}"`);
    await page.keyboard.press("4");
    await page.waitForSelector("#st-rows .st-row");
    const before = await page.locator(".st-row").count();
    await page.evaluate(async (bytes) => {                 // same path as a file dropped on the window
      const f = new File([new Uint8Array(bytes)], "Nora Test - Lumière.mp3", { type: "audio/mpeg" });
      const dt = new DataTransfer(); dt.items.add(f);
      window.dispatchEvent(new DragEvent("drop", { dataTransfer: dt, bubbles: true, cancelable: true }));
    }, [...fs.readFileSync(mp3)]);
    await page.waitForFunction((n) => document.querySelectorAll(".st-row").length === n + 1, before);
    assert.ok(await page.locator(".st-row.on", { hasText: "Lumière" }).count(), "imported file is selected");
    await page.click('[data-p="clarte"]');
    await page.click("#ab-make");
    await page.waitForSelector("#ab-play", { timeout: 60000 });
    await page.click("#ab-play");
    await page.waitForFunction(() => document.querySelector("#ab-bar i").style.width && parseFloat(document.querySelector("#ab-bar i").style.width) > 1);
    await page.keyboard.press("a");
    assert.ok(await page.locator('#ab-switch [data-ab="a"].on').count());
    await shot("e2e-studio");
    await page.click("#ab-play");
    await page.click("#st-go");
    await page.waitForSelector(".toast.ok >> text=Remaster lancé");
    for (let i = 0; i < 120 && (await api("/api/jobs")).some((j) => j.kind === "remaster" && j.status !== "done" && j.status !== "error"); i++) await page.waitForTimeout(500);
    const job = (await api("/api/jobs")).find((j) => j.kind === "remaster");
    assert.equal(job.status, "done", job.error);
    assert.match(job.filepath, /Nora Test - Lumière \(Remaster\)\.flac$/);
    await page.waitForFunction(() => [...document.querySelectorAll(".st-row")].some((r) => r.textContent.includes("(Remaster)")));
    for (const p of (await api("/api/library")).filter((t) => /Lumière/.test(t.path))) await api("/api/file", { method: "DELETE", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ path: p.path }) });
  });

  await step("historique", async () => {
    await page.keyboard.press("5");
    await page.waitForSelector("#history-list .job");
    assert.equal(await page.locator("#history-list .job").count(), 2);
  });

  await step("import d'une liste de liens (.txt) et collage de plusieurs liens", async () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "moonjor-list-"));
    const list = path.join(dir, "ma-liste.txt");
    fs.writeFileSync(list, "Ma liste du week-end\nhttps://www.youtube.com/watch?v=e2eTrack000\n" +
      "https://www.youtube.com/watch?v=e2eTrack001&list=RDe2eTrack001\nhttps://www.youtube.com/watch?v=e2eTrack000\n");
    await page.keyboard.press("1");
    const before = (await api("/api/jobs")).length;
    await page.setInputFiles("#import-file", list);
    await page.waitForSelector(".batch-row");
    assert.equal(await page.locator(".batch-row").count(), 2, "duplicates removed, text ignored");
    assert.deepEqual(await page.locator(".batch-row .kind").allInnerTexts(), ["Vidéo", "Vidéo"], "a Mix link counts as one song");
    await shot("e2e-batch");
    await page.click("#batch-go");
    await page.waitForFunction(() => /✓ 2 titres ajoutés/.test(document.getElementById("batch-label").textContent), null, { timeout: 15000 });
    assert.equal((await api("/api/jobs")).length, before + 2);
    await page.evaluate(() => {
      const dt = new DataTransfer();
      dt.setData("text/plain", "regarde ça https://youtu.be/aaaaaaaaaaa\net ça https://youtu.be/bbbbbbbbbbb");
      document.getElementById("omni").dispatchEvent(new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true }));
    });
    await page.waitForFunction(() => document.querySelectorAll(".batch-row").length === 2 && !document.getElementById("batch-go").dataset.busy);
    for (let i = 0; i < 120 && (await api("/api/jobs")).some((j) => ["queued", "downloading", "processing"].includes(j.status)); i++) await page.waitForTimeout(500);
  });

  await step("éditeur de tags : titre, artiste, pochette, renommage", async () => {
    const png = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "moonjor-png-")), "cover.png");
    execSync(`ffmpeg -loglevel error -y -f lavfi -i color=c=0x2266ff:s=900x500 -frames:v 1 "${png}"`);
    await page.keyboard.press("3");
    await page.waitForSelector(".lt");
    if (await page.locator(".lib-grid.list").count()) await page.click("#lib-view");
    await page.click(".lt >> nth=0 >> [data-more]");
    await page.click('[data-x="tags"]');
    await page.waitForSelector(".modal-card.tageditor");
    await page.fill("#te-title", "Get Lucky");
    await page.fill("#te-artist", "Daft Punk");
    await page.fill("#te-album", "Random Access Memories");
    await page.fill("#te-date", "2013");
    await page.setInputFiles("#te-file", png);
    await page.waitForFunction(() => document.querySelector("#te-cov img")?.src.startsWith("data:image"));
    await shot("e2e-tags");
    await page.click('[data-te="save"]');
    await page.waitForSelector(".toast.ok");
    await page.waitForFunction(() => [...document.querySelectorAll(".lt b")].some((b) => b.textContent.includes("Get Lucky")));
    const lib = await api("/api/library");
    const t = lib.find((x) => x.name === "Daft Punk - Get Lucky");
    assert.ok(t, "file renamed to Artiste - Titre");
    const tg = await api(`/api/tags?path=${encodeURIComponent(t.path)}`);
    assert.deepEqual([tg.title, tg.artist, tg.album, tg.date], ["Get Lucky", "Daft Punk", "Random Access Memories", "2013"]);
    await page.waitForFunction(() => { const i = [...document.querySelectorAll(".lt")].find((x) => x.textContent.includes("Get Lucky"))?.querySelector(".cov img");
      return i && i.complete && i.naturalWidth === 1000 && i.naturalHeight === 1000; });
  });

  await step("réglages : thème, modèle, simultanés", async () => {
    await page.keyboard.press("6");
    await page.click('[data-acc="sunset"]');
    assert.equal(await page.evaluate(() => document.documentElement.dataset.accent), "sunset");
    await page.click('[data-tpl="%(track,title)s"]');
    await page.locator("#set-concurrency").fill("5");
    await page.waitForTimeout(800);
    const s = await api("/api/settings");
    assert.deepEqual([s.accent, s.filename_template, s.concurrency], ["sunset", "%(track,title)s", 5]);
    await page.waitForFunction(() => /Version \d/.test(document.getElementById("ub-version").textContent));
    assert.match(await page.locator("#ub-pill").innerText(), /\S/);
    assert.match(await page.locator("#ext-path").inputValue(), /extension$/);
    await page.reload(); await page.keyboard.press("5");
    assert.equal(await page.evaluate(() => document.documentElement.dataset.accent), "sunset");
    await shot("e2e-settings");
  });

  await step("affichage mobile", async () => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.keyboard.press("1");
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
    assert.equal(overflow, false);
    await shot("e2e-mobile");
  });

  assert.deepEqual(errors, [], "no JavaScript errors");
  console.log("\n✅ Tous les tests UI sont passés");
  await browser.close();
})().catch((e) => { console.error("\n❌", e.message); process.exit(1); });
