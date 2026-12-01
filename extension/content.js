// Injects a « Télécharger avec Moonjor » button under YouTube videos.
(() => {
  if (window.__moonjor) return;
  window.__moonjor = true;

  const FORMATS = [
    { label: "MP3 · 320 kbps", options: { format: "mp3", quality: "320" } },
    { label: "M4A · 256 kbps", options: { format: "m4a", quality: "256" } },
    { label: "FLAC · sans perte", options: { format: "flac", quality: "0" } },
    { label: "OPUS · 160 kbps", options: { format: "opus", quality: "160" } },
    { label: "MP4 · 1080p", options: { format: "mp4", quality: "1080" } },
  ];
  const isMusic = location.hostname === "music.youtube.com";

  const CSS = `
    :host { all: initial; display: inline-flex; margin-left: 8px; vertical-align: middle; font-family: "Roboto", "Arial", sans-serif; position: relative; z-index: 2000; }
    :host(.floating) { position: fixed; right: 24px; bottom: 96px; margin: 0; }
    .wrap { display: inline-flex; height: 36px; border-radius: 18px; overflow: visible; position: relative;
      background: linear-gradient(120deg, #8b5cf6, #ec4899); box-shadow: 0 6px 18px -6px rgba(139, 92, 246, .8); }
    button { all: unset; cursor: pointer; display: inline-flex; align-items: center; gap: 8px; color: #fff; font-size: 14px; font-weight: 500; white-space: nowrap; }
    .main { padding: 0 14px 0 12px; border-radius: 18px 0 0 18px; }
    .more { padding: 0 10px; border-left: 1px solid rgba(255,255,255,.3); border-radius: 0 18px 18px 0; }
    button:hover { background: rgba(255,255,255,.12); }
    button:focus-visible { outline: 2px solid #fff; outline-offset: -2px; }
    svg { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
    .moon { fill: #fff; stroke: none; }
    .menu { position: absolute; top: 42px; right: 0; min-width: 230px; padding: 6px; border-radius: 14px; background: #1c1826;
      border: 1px solid rgba(255,255,255,.12); box-shadow: 0 18px 40px -10px rgba(0,0,0,.7); display: none; flex-direction: column; }
    :host(.floating) .menu { top: auto; bottom: 42px; }
    .menu.open { display: flex; }
    .menu button { padding: 10px 12px; border-radius: 9px; font-size: 13.5px; color: #eee; justify-content: space-between; }
    .menu button:hover { background: rgba(255,255,255,.08); }
    .menu small { color: #9b97ad; font-size: 11.5px; }
    .menu hr { border: 0; border-top: 1px solid rgba(255,255,255,.1); margin: 4px 6px; }
    .spin { width: 14px; height: 14px; border: 2px solid rgba(255,255,255,.4); border-top-color: #fff; border-radius: 50%; animation: s .7s linear infinite; }
    @keyframes s { to { transform: rotate(360deg); } }
    .ok .wrap { background: #10b981; box-shadow: none; }
    .bad .wrap { background: #e11d48; box-shadow: none; }
    .tip { position: absolute; top: 42px; left: 0; width: 260px; padding: 10px 12px; border-radius: 12px; background: #1c1826; color: #ddd;
      font-size: 12.5px; line-height: 1.45; border: 1px solid rgba(255,255,255,.12); display: none; }
    :host(.floating) .tip { top: auto; bottom: 42px; left: auto; right: 0; }
    .bad .tip { display: block; }
    .tip a { color: #c4b5fd; cursor: pointer; text-decoration: underline; }
  `;
  const MOON = `<svg viewBox="0 0 24 24"><path class="moon" d="M20.5 14.2A8.5 8.5 0 1 1 9.8 3.5a7 7 0 0 0 10.7 10.7Z"/></svg>`;
  const CHEV = `<svg viewBox="0 0 24 24"><path d="m6 9 6 6 6-6"/></svg>`;

  let host, root, label, menu, resetTimer;

  function build() {
    host = document.createElement("moonjor-download");
    root = host.attachShadow({ mode: "open" });
    root.innerHTML = `<style>${CSS}</style>
      <div class="box"><div class="wrap">
        <button class="main" title="Télécharger avec Moonjor (format par défaut)">${MOON}<span class="label">Télécharger</span></button>
        <button class="more" title="Choisir le format" aria-haspopup="menu">${CHEV}</button>
        <div class="menu" role="menu"></div>
      </div><div class="tip"></div></div>`;
    label = root.querySelector(".label");
    menu = root.querySelector(".menu");
    root.querySelector(".main").addEventListener("click", (e) => { e.stopPropagation(); send({}); });
    root.querySelector(".more").addEventListener("click", (e) => { e.stopPropagation(); toggleMenu(); });
    menu.addEventListener("click", (e) => {
      const b = e.target.closest("button[data-i]"); if (!b) return;
      e.stopPropagation();
      menu.classList.remove("open");
      const i = +b.dataset.i;
      send(i === -1 ? { whole_playlist: true } : { ...FORMATS[i].options });
    });
    root.querySelector(".tip").addEventListener("click", (e) => {
      if (e.target.closest("[data-launch]")) location.href = `moonjor://download?url=${encodeURIComponent(currentUrl())}`;
    });
    document.addEventListener("click", () => menu.classList.remove("open"));
  }

  function toggleMenu() {
    const list = new URL(location.href).searchParams.get("list");
    menu.innerHTML = FORMATS.map((f, i) => `<button data-i="${i}" role="menuitem">${f.label}</button>`).join("") +
      (list ? `<hr><button data-i="-1" role="menuitem">Toute la playlist <small>format par défaut</small></button>` : "");
    menu.classList.toggle("open");
  }

  function currentUrl() {
    const u = new URL(location.href);
    if (u.pathname.startsWith("/shorts/")) return `https://www.youtube.com/watch?v=${u.pathname.split("/")[2]}`;
    return u.href;
  }

  function meta() {
    const v = new URL(currentUrl()).searchParams.get("v");
    const title = document.querySelector("ytd-watch-metadata h1 yt-formatted-string, ytd-watch-metadata h1, ytmusic-player-bar .title")?.textContent?.trim()
      || document.title.replace(/ - YouTube( Music)?$/, "");
    const channel = document.querySelector("ytd-watch-metadata ytd-channel-name a, #owner ytd-channel-name a, ytmusic-player-bar .byline a")?.textContent?.trim() || "";
    return { title, channel, thumbnail: v ? `https://i.ytimg.com/vi/${v}/mqdefault.jpg` : "" };
  }

  // tip is plain text (it may come from the app); only the "not running" tip has a link, built here
  function setState(cls, text, tip = "", launchLink = false) {
    clearTimeout(resetTimer);
    const box = root.querySelector(".box");
    box.className = `box ${cls}`;
    label.textContent = text;
    const t = root.querySelector(".tip");
    t.textContent = tip;
    if (launchLink) {
      const a = document.createElement("a");
      a.dataset.launch = "1";
      a.textContent = "Lancer Moonjor et télécharger";
      t.append(" ", a);
    }
    if (cls === "ok" || cls === "bad") resetTimer = setTimeout(() => setState("", "Télécharger"), cls === "bad" ? 7000 : 2600);
  }

  async function send(options) {
    const main = root.querySelector(".main");
    main.querySelector("svg").outerHTML = `<span class="spin"></span>`;
    setState("", "Envoi…");
    let r;
    try { r = await chrome.runtime.sendMessage({ type: "download", url: currentUrl(), options, meta: meta() }); }
    catch (e) { r = { ok: false, error: "Extension rechargée : actualise la page" }; }
    main.querySelector(".spin")?.replaceWith(Object.assign(document.createElement("span"), { innerHTML: MOON }).firstChild);
    if (r.ok) setState("ok", r.count > 1 ? `${r.count} titres ajoutés` : "Ajouté à Moonjor ✓");
    else if (r.notRunning) setState("bad", "Moonjor fermé", "Moonjor n'est pas lancé sur cet ordinateur.", true);
    else setState("bad", "Erreur", r.error || "Erreur inconnue");
  }

  function mount() {
    if (!/\/(watch|shorts\/)/.test(location.pathname)) { host?.remove(); return; }
    if (!host) build();
    if (isMusic) {
      host.classList.add("floating");
      if (!host.isConnected) document.body.appendChild(host);
      return;
    }
    const target = document.querySelector("ytd-watch-metadata #top-level-buttons-computed")
      || document.querySelector("ytd-watch-metadata #actions-inner #menu")
      || document.querySelector("#above-the-fold #top-row #actions");
    if (target) {
      host.classList.remove("floating");
      if (host.parentElement !== target) target.appendChild(host);
    } else if (location.pathname.startsWith("/shorts/") && !host.isConnected) {
      host.classList.add("floating");
      document.body.appendChild(host);
    }
  }

  let pending = null;
  const schedule = () => { if (!pending) pending = setTimeout(() => { pending = null; mount(); }, 300); };
  document.addEventListener("yt-navigate-finish", schedule);
  window.addEventListener("popstate", schedule);
  new MutationObserver(() => { if (!host || !host.isConnected) schedule(); }).observe(document.documentElement, { childList: true, subtree: true });
  mount();
})();
