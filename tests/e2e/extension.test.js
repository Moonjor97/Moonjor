// Chrome extension end-to-end test.
//   PORT=8765 python tests/e2e/server.py &   then   node tests/e2e/extension.test.js
// YouTube pages are replaced by a minimal local copy of the watch-page layout (network-free).
const { chromium } = require("playwright");
const assert = require("assert");
const path = require("path");
const os = require("os");
const fs = require("fs");

const EXT = path.resolve(__dirname, "../../extension");
const APP = "http://127.0.0.1:8765";
const SHOTS = process.env.SHOTS;

const watchPage = (title, channel) => `<!doctype html><html dark><head><meta charset="utf-8"><title>${title} - YouTube</title>
<style>body{background:#0f0f0f;color:#fff;font-family:Roboto,Arial;margin:0;padding:24px 40px}
.player{width:854px;max-width:100%;aspect-ratio:16/9;background:linear-gradient(135deg,#222,#444);border-radius:12px}
h1{font-size:20px;margin:12px 0}#top-row{display:flex;align-items:center;justify-content:space-between}
#top-level-buttons-computed{display:flex;gap:8px;align-items:center}
.yt-btn{height:36px;padding:0 16px;border-radius:18px;background:#272727;color:#fff;display:inline-flex;align-items:center}</style></head>
<body><div class="player"></div>
<ytd-watch-metadata><h1><yt-formatted-string>${title}</yt-formatted-string></h1>
<div id="top-row"><div id="owner"><ytd-channel-name><a>${channel}</a></ytd-channel-name></div>
<div id="actions"><div id="actions-inner"><div id="menu"><div id="top-level-buttons-computed">
<span class="yt-btn">👍 12 k</span><span class="yt-btn">Partager</span></div></div></div></div></div>
</ytd-watch-metadata></body></html>`;

(async () => {
  const userDir = fs.mkdtempSync(path.join(os.tmpdir(), "moonjor-ext-"));
  const ctx = await chromium.launchPersistentContext(userDir, {
    headless: true, channel: "chromium", viewport: { width: 1280, height: 800 },
    args: [`--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`],
  });
  const step = async (name, fn) => { process.stdout.write(`• ${name} … `); await fn(); console.log("ok"); };
  const jobs = () => fetch(`${APP}/api/jobs`).then((r) => r.json());
  await ctx.route("https://www.youtube.com/watch**", (route) => {
    const v = new URL(route.request().url()).searchParams.get("v");
    route.fulfill({ contentType: "text/html", body: v === "e2eTrack001" ? watchPage("Kavinsky Test - Nightcall", "Kavinsky Test") : watchPage("Daft Test - One More Time", "Daft Test") });
  });
  await ctx.route("https://i.ytimg.com/**", (r) => r.fulfill({ status: 404 }));

  let sw = ctx.serviceWorkers()[0] || await ctx.waitForEvent("serviceworker");
  const extId = sw.url().split("/")[2];
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));

  await step("le bouton apparaît sous la vidéo, à côté de Partager", async () => {
    await page.goto("https://www.youtube.com/watch?v=e2eTrack000");
    await page.waitForSelector("#top-level-buttons-computed moonjor-download", { timeout: 10000 });
    assert.equal(await page.locator("moonjor-download .label").innerText(), "Télécharger");
    if (SHOTS) await page.screenshot({ path: `${SHOTS}/ext-button.png`, clip: { x: 0, y: 470, width: 1280, height: 140 } });
  });

  await step("clic → ajouté dans la file de Moonjor avec titre et chaîne", async () => {
    const before = (await jobs()).length;
    await page.click("moonjor-download .main");
    await page.waitForFunction(() => document.querySelector("moonjor-download").shadowRoot.querySelector(".label").textContent.includes("Ajouté"));
    const js = await jobs();
    assert.equal(js.length, before + 1);
    assert.equal(js[0].url, "https://www.youtube.com/watch?v=e2eTrack000");
    assert.equal(js[0].title, "Daft Test - One More Time");
    assert.equal(js[0].channel, "Daft Test");
  });

  await step("menu des formats → FLAC", async () => {
    await page.click("moonjor-download .more");
    assert.equal(await page.locator("moonjor-download .menu button").count(), 5);
    if (SHOTS) await page.screenshot({ path: `${SHOTS}/ext-menu.png`, clip: { x: 300, y: 470, width: 980, height: 300 } });
    await page.click('moonjor-download .menu button[data-i="2"]');
    await page.waitForFunction(() => document.querySelector("moonjor-download").shadowRoot.querySelector(".box").classList.contains("ok"));
    assert.equal((await jobs())[0].format, "flac");
  });

  await step("navigation YouTube (SPA) : le bouton suit la nouvelle vidéo", async () => {
    await page.goto("https://www.youtube.com/watch?v=e2eTrack001");
    await page.waitForSelector("moonjor-download");
    await page.click("moonjor-download .main");
    await page.waitForFunction(() => document.querySelector("moonjor-download").shadowRoot.querySelector(".box").classList.contains("ok"));
    const j = (await jobs())[0];
    assert.equal(j.url, "https://www.youtube.com/watch?v=e2eTrack001");
    assert.equal(j.title, "Kavinsky Test - Nightcall");
  });

  await step("les téléchargements lancés depuis Chrome se terminent", async () => {
    for (let i = 0; i < 180; i++) {
      const js = (await jobs()).slice(0, 3);
      if (js.every((j) => j.status === "done")) return;
      assert.ok(!js.some((j) => j.status === "error"), JSON.stringify(js.map((j) => j.error)));
      await new Promise((r) => setTimeout(r, 1000));
    }
    throw new Error("timeout");
  });

  await step("popup : connecté, liste des téléchargements", async () => {
    const pop = await ctx.newPage();
    await pop.setViewportSize({ width: 340, height: 560 });
    await pop.goto(`chrome-extension://${extId}/popup.html`);
    await pop.waitForSelector(".dot.ok");
    await pop.waitForSelector(".job.done");
    assert.ok((await pop.locator(".job").count()) >= 3);
    if (SHOTS) await pop.screenshot({ path: `${SHOTS}/ext-popup.png` });
    await pop.close();
  });

  await step("Moonjor détecte l'extension (assistant ✅)", async () => {
    const d = await fetch(`${APP}/api/extension`).then((r) => r.json());
    assert.equal(d.connected, true);
    assert.equal(d.version, "1.2.0");
    const app = await ctx.newPage();
    await app.goto(`${APP}/#extension`);
    await app.waitForSelector(".modal-card.guide");
    await app.waitForSelector(".gwait.ok", { timeout: 8000 });
    assert.match(await app.locator("#ext-status").innerText(), /connectée/);
    if (SHOTS) await app.screenshot({ path: `${SHOTS}/ext-guide.png` });
    await app.close();
  });

  await step("le service worker parle à l'app (statut + port)", async () => {
    const st = await sw.evaluate(async () => {
      const r = await fetch("http://127.0.0.1:8765/api/status"); return r.json();
    });
    assert.equal(st.app, "moonjor");
  });

  assert.deepEqual(errors, []);
  console.log("\n✅ Extension Chrome : tous les tests sont passés");
  await ctx.close();
})().catch((e) => { console.error("\n❌", e.message); process.exit(1); });
