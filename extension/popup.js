const $ = (s) => document.querySelector(s);
const FORMATS = [["mp3", "MP3", "320"], ["m4a", "M4A", "256"], ["flac", "FLAC", "0"], ["opus", "OPUS", "160"], ["mp4", "MP4", "1080"]];
const send = (msg) => chrome.runtime.sendMessage(msg);
let fmt = "mp3", tab = null, pollTimer;

function videoInfo(url) {
  try {
    const u = new URL(url);
    if (!/(^|\.)youtube\.com$|^youtu\.be$/.test(u.hostname)) return null;
    let v = u.searchParams.get("v");
    if (u.hostname === "youtu.be") v = u.pathname.slice(1);
    if (u.pathname.startsWith("/shorts/")) v = u.pathname.split("/")[2];
    const list = u.searchParams.get("list");
    if (!v && !(list && u.pathname === "/playlist")) return null;
    return { v, list, playlistOnly: !v };
  } catch { return null; }
}

function renderFormats() {
  $("#formats").innerHTML = FORMATS.map(([id, label]) => `<button data-f="${id}" class="${id === fmt ? "on" : ""}">${label}</button>`).join("");
}

$("#formats").addEventListener("click", (e) => {
  const b = e.target.closest("[data-f]"); if (!b) return;
  fmt = b.dataset.f;
  chrome.storage.local.set({ fmt });
  renderFormats();
});

$("#go").addEventListener("click", async () => {
  const btn = $("#go"), info = videoInfo(tab.url);
  const [, , quality] = FORMATS.find(([id]) => id === fmt);
  btn.disabled = true; btn.textContent = "Envoi…";
  const r = await send({ type: "download", url: tab.url,
    options: { format: fmt, quality, whole_playlist: info.playlistOnly || $("#whole").checked },
    meta: { title: tab.title.replace(/ - YouTube( Music)?$/, ""), thumbnail: info.v ? `https://i.ytimg.com/vi/${info.v}/mqdefault.jpg` : "" } });
  if (r.ok) { btn.classList.add("done"); btn.textContent = r.count > 1 ? `✓ ${r.count} titres ajoutés` : "✓ Ajouté à Moonjor"; loadJobs(); }
  else { btn.textContent = r.notRunning ? "Moonjor n'est pas lancé" : r.error; }
  setTimeout(() => { btn.disabled = false; btn.classList.remove("done"); btn.textContent = info.playlistOnly ? "Télécharger la playlist" : "Télécharger"; }, 2500);
});

$("#launch").addEventListener("click", () => chrome.tabs.update(tab.id, { url: tab.url && videoInfo(tab.url) ? `moonjor://download?url=${encodeURIComponent(tab.url)}` : "moonjor://open" }));
$("#open").addEventListener("click", () => send({ type: "openApp" }));

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
async function loadJobs() {
  const r = await send({ type: "jobs" });
  if (!r.ok) return;
  const jobs = r.jobs.slice(0, 5);
  $("#jobs-wrap").hidden = !jobs.length;
  const label = { queued: "En attente", downloading: "", processing: "Conversion", done: "Terminé", error: "Erreur", cancelled: "Annulé" };
  $("#jobs").innerHTML = jobs.map((j) => `<div class="job ${j.status}"><b title="${esc(j.title)}">${esc(j.title)}</b>
    <small>${j.status === "downloading" ? Math.round(j.progress) + " %" : label[j.status]}</small>
    <div class="bar"><i style="width:${j.status === "done" ? 100 : j.progress || 0}%"></i></div></div>`).join("");
}

(async function init() {
  [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  fmt = (await chrome.storage.local.get("fmt")).fmt || "mp3";
  renderFormats();
  const st = await send({ type: "status" });
  $("#dot").className = `dot ${st.running ? "ok" : "bad"}`;
  $("#state").textContent = st.running ? "Connecté à l'application" : "Application fermée";
  const info = tab?.url ? videoInfo(tab.url) : null;
  if (!st.running) { $("#offline").hidden = false; return; }
  if (info) {
    $("#video").hidden = false;
    $("#title").textContent = tab.title.replace(/ - YouTube( Music)?$/, "");
    if (info.v) $("#thumb").style.backgroundImage = `url(https://i.ytimg.com/vi/${info.v}/mqdefault.jpg)`;
    else $("#thumb").hidden = true;
    $("#pl-row").hidden = !(info.list && info.v);
    if (info.playlistOnly) $("#go").textContent = "Télécharger la playlist";
  } else $("#novideo").hidden = false;
  loadJobs();
  pollTimer = setInterval(loadJobs, 1000);
})();
