// Moonjor extension service worker: talks to the Moonjor app running on this computer.
const PORTS = [8765, 8766, 8767, 8768, 8769, 8770];
const VIDEO_PATTERNS = ["*://www.youtube.com/watch*", "*://m.youtube.com/watch*", "*://music.youtube.com/watch*",
  "*://youtu.be/*", "*://www.youtube.com/shorts/*", "*://www.youtube.com/playlist*", "*://music.youtube.com/playlist*"];
let cachedPort = null;

async function ping(port) {
  try {
    const r = await fetch(`http://127.0.0.1:${port}/api/status`, { signal: AbortSignal.timeout(900) });
    const d = await r.json();
    return d.app === "moonjor" ? d : null;
  } catch { return null; }
}

async function findServer() {
  if (cachedPort) { const d = await ping(cachedPort); if (d) return { port: cachedPort, status: d }; }
  for (const port of PORTS) {
    const d = await ping(port);
    if (d) {
      cachedPort = port;
      fetch(`http://127.0.0.1:${port}/api/extension/hello`, { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ version: chrome.runtime.getManifest().version }) }).catch(() => {});
      return { port, status: d };
    }
  }
  cachedPort = null;
  return null;
}

async function call(path, body) {
  const srv = await findServer();
  if (!srv) { const e = new Error("Moonjor n'est pas lancé"); e.notRunning = true; throw e; }
  const r = await fetch(`http://127.0.0.1:${srv.port}${path}`, body === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.error || `Erreur ${r.status}`);
  return d;
}

const launchUrl = (url) => `moonjor://download?url=${encodeURIComponent(url)}`;

async function download(url, options = {}, meta = {}) {
  try {
    const d = await call("/api/enqueue-url", { url, options, meta });
    return { ok: true, count: d.count, playlist: d.playlist };
  } catch (e) {
    return { ok: false, notRunning: !!e.notRunning, error: e.message, launch: launchUrl(url) };
  }
}

chrome.runtime.onMessage.addListener((msg, _sender, reply) => {
  (async () => {
    switch (msg.type) {
      case "status": {
        const srv = await findServer();
        return srv ? { running: true, port: srv.port, settings: srv.status.settings, version: srv.status.ytdlp } : { running: false };
      }
      case "download": return download(msg.url, msg.options, msg.meta);
      case "jobs": try { return { ok: true, jobs: await call("/api/jobs") }; } catch (e) { return { ok: false, error: e.message }; }
      case "openApp": {
        const srv = await findServer();
        chrome.tabs.create({ url: srv ? `http://127.0.0.1:${srv.port}` : "moonjor://open" });
        return { ok: true };
      }
      default: return { ok: false, error: "message inconnu" };
    }
  })().then(reply);
  return true; // async reply
});

// Right-click menu on YouTube links and pages
chrome.runtime.onStartup.addListener(() => { findServer(); });
chrome.runtime.onInstalled.addListener(() => {
  findServer();  // lets Moonjor show "extension connected" right after installation
  chrome.contextMenus.removeAll(() => {
    chrome.contextMenus.create({ id: "moonjor-link", title: "Télécharger avec Moonjor", contexts: ["link"], targetUrlPatterns: VIDEO_PATTERNS });
    chrome.contextMenus.create({ id: "moonjor-page", title: "Télécharger cette vidéo avec Moonjor", contexts: ["page", "video"], documentUrlPatterns: VIDEO_PATTERNS });
  });
});

function flash(text, color) {
  chrome.action.setBadgeBackgroundColor({ color });
  chrome.action.setBadgeText({ text });
  setTimeout(() => chrome.action.setBadgeText({ text: "" }), 3000);
}

chrome.contextMenus.onClicked.addListener(async (info, tab) => {
  const url = info.linkUrl || info.pageUrl;
  const r = await download(url);
  if (r.ok) flash("✓", "#10b981");
  else if (r.notRunning && tab?.id) chrome.tabs.update(tab.id, { url: r.launch }); // starts Moonjor through moonjor://
  else flash("!", "#e11d48");
});
