/* ═══════════════════════════  Moonjor front-end  ═══════════════════════════ */
"use strict";

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/* ───────────── Icons (Lucide-style, MIT) ───────────── */
const ICONS = {
  compass: '<circle cx="12" cy="12" r="10"/><path d="m16.24 7.76-2.12 6.36-6.36 2.12 2.12-6.36 6.36-2.12z"/>',
  download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/><path d="M12 15V3"/>',
  library: '<path d="m16 6 4 14"/><path d="M12 6v14"/><path d="M8 8v12"/><path d="M4 4v16"/>',
  clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
  settings: '<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/>',
  sparkles: '<path d="m12 3-1.9 5.8a2 2 0 0 1-1.3 1.3L3 12l5.8 1.9a2 2 0 0 1 1.3 1.3L12 21l1.9-5.8a2 2 0 0 1 1.3-1.3L21 12l-5.8-1.9a2 2 0 0 1-1.3-1.3Z"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  link: '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
  clipboard: '<rect width="8" height="4" x="8" y="2" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/>',
  "arrow-right": '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
  "arrow-left": '<path d="M19 12H5"/><path d="m12 19-7-7 7-7"/>',
  "chevron-down": '<path d="m6 9 6 6 6-6"/>',
  sliders: '<path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6"/>',
  folder: '<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>',
  broom: '<path d="m7 21-4.3-4.3c-1-1-1-2.5 0-3.4l9.6-9.6c1-1 2.5-1 3.4 0l5.6 5.6c1 1 1 2.5 0 3.4L13 21"/><path d="M22 21H7"/><path d="m5 11 9 9"/>',
  grid: '<rect width="7" height="7" x="3" y="3" rx="1"/><rect width="7" height="7" x="14" y="3" rx="1"/><rect width="7" height="7" x="14" y="14" rx="1"/><rect width="7" height="7" x="3" y="14" rx="1"/>',
  list: '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
  play: '<path d="M6 3.5v17a1 1 0 0 0 1.5.86l14-8.5a1 1 0 0 0 0-1.72l-14-8.5A1 1 0 0 0 6 3.5z"/>',
  pause: '<rect x="5" y="3" width="5" height="18" rx="1.5"/><rect x="14" y="3" width="5" height="18" rx="1.5"/>',
  trash: '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>',
  zap: '<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/>',
  palette: '<circle cx="13.5" cy="6.5" r=".5"/><circle cx="17.5" cy="10.5" r=".5"/><circle cx="8.5" cy="7.5" r=".5"/><circle cx="6.5" cy="12.5" r=".5"/><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.93 0 1.65-.75 1.65-1.69 0-.44-.18-.84-.44-1.13-.29-.29-.44-.65-.44-1.13a1.64 1.64 0 0 1 1.67-1.67h2c3.05 0 5.55-2.5 5.55-5.55C21.97 6.01 17.46 2 12 2z"/>',
  keyboard: '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="M6 8h.01M10 8h.01M14 8h.01M18 8h.01M8 12h.01M12 12h.01M16 12h.01M7 16h10"/>',
  shuffle: '<path d="M2 18h1.4c1.3 0 2.5-.6 3.3-1.7l6.1-8.6c.7-1.1 2-1.7 3.3-1.7H22"/><path d="m18 2 4 4-4 4"/><path d="M2 6h1.9c1.5 0 2.9.9 3.6 2.2"/><path d="M22 18h-5.9c-1.3 0-2.6-.7-3.3-1.8l-.5-.8"/><path d="m18 14 4 4-4 4"/>',
  "skip-back": '<path d="M19 20 9 12l10-8v16z"/><path d="M5 19V5"/>',
  "skip-forward": '<path d="m5 4 10 8-10 8V4z"/><path d="M19 5v14"/>',
  repeat: '<path d="m17 2 4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/><path d="m7 22-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/>',
  "repeat-1": '<path d="m17 2 4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/><path d="m7 22-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/><path d="M11 10h1v4"/>',
  volume: '<path d="M11 5 6 9H2v6h4l5 4V5z"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/>',
  "volume-x": '<path d="M11 5 6 9H2v6h4l5 4V5z"/><path d="m22 9-6 6M16 9l6 6"/>',
  x: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  retry: '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>',
  eye: '<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>',
  user: '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
  calendar: '<rect width="18" height="18" x="3" y="4" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
  heart: '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>',
  music: '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
  more: '<circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/><circle cx="5" cy="12" r="1"/>',
  external: '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
  plus: '<path d="M5 12h14"/><path d="M12 5v14"/>',
  scissors: '<circle cx="6" cy="6" r="3"/><path d="M8.12 8.12 12 12"/><path d="M20 4 8.12 15.88"/><circle cx="6" cy="18" r="3"/><path d="M14.8 14.8 20 20"/>',
  alert: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4M12 17h.01"/>',
  layers: '<path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z"/><path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65"/><path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65"/>',
  tag: '<path d="M12.59 2.59A2 2 0 0 0 11.17 2H4a2 2 0 0 0-2 2v7.17a2 2 0 0 0 .59 1.42l8.7 8.7a2.43 2.43 0 0 0 3.42 0l6.58-6.58a2.43 2.43 0 0 0 0-3.42z"/><circle cx="7.5" cy="7.5" r=".5"/>',
  image: '<rect width="18" height="18" x="3" y="3" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.09-3.09a2 2 0 0 0-2.82 0L6 21"/>',
  gauge: '<path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
  film: '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M7 3v18M3 7.5h4M3 12h18M3 16.5h4M17 3v18M17 7.5h4M17 16.5h4"/>',
  mic: '<path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><path d="M12 19v3"/>',
  bell: '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>',
  puzzle: '<path d="M15.39 4.39a1 1 0 0 0 1.68-.47 2.5 2.5 0 1 1 3.01 3.01 1 1 0 0 0-.47 1.68l1.68 1.68a2.41 2.41 0 0 1 0 3.41l-1.68 1.69a1 1 0 0 1-1.68-.47 2.5 2.5 0 1 0-3.01 3.01 1 1 0 0 1 .47 1.68l-1.68 1.68a2.41 2.41 0 0 1-3.41 0l-1.69-1.68a1 1 0 0 0-1.68.47 2.5 2.5 0 1 1-3.01-3.01 1 1 0 0 0 .47-1.68l-1.68-1.68a2.41 2.41 0 0 1 0-3.41L4.39 8.6a1 1 0 0 1 1.68.47 2.5 2.5 0 1 0 3.01-3.01 1 1 0 0 1-.47-1.68l1.68-1.68a2.41 2.41 0 0 1 3.41 0z"/>',
  power: '<path d="M12 2v10"/><path d="M18.4 6.6a9 9 0 1 1-12.77.04"/>',
  upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m17 8-5-5-5 5"/><path d="M12 3v12"/>',
  save: '<path d="M15.2 3a2 2 0 0 1 1.4.6l3.8 3.8a2 2 0 0 1 .6 1.4V19a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/><path d="M17 21v-7a1 1 0 0 0-1-1H8a1 1 0 0 0-1 1v7M7 3v4a1 1 0 0 0 1 1h7"/>',
};
const ico = (n, cls = "ico") => `<svg class="${cls}" viewBox="0 0 24 24">${ICONS[n] || ""}</svg>`;
function hydrateIcons(root = document) {
  $$("svg[data-i]", root).forEach((s) => { s.setAttribute("viewBox", "0 0 24 24"); s.innerHTML = ICONS[s.dataset.i] || ""; });
}

/* ───────────── Formatting ───────────── */
const fmtDur = (s) => {
  if (s == null || isNaN(s)) return "";
  s = Math.max(0, Math.round(s));
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), ss = String(s % 60).padStart(2, "0");
  return h ? `${h}:${String(m).padStart(2, "0")}:${ss}` : `${m}:${ss}`;
};
const fmtNum = (n) => n == null ? "" : new Intl.NumberFormat("fr-FR", { notation: "compact", maximumFractionDigits: 1 }).format(n);
const fmtBytes = (b) => { if (!b) return ""; const u = ["o", "Ko", "Mo", "Go"]; let i = 0; while (b >= 1024 && i < 3) { b /= 1024; i++; } return `${b.toFixed(i > 1 ? 1 : 0)} ${u[i]}`; };
const fmtDay = (d) => d && d.length === 8 ? new Date(`${d.slice(0, 4)}-${d.slice(4, 6)}-${d.slice(6)}`).toLocaleDateString("fr-FR", { day: "numeric", month: "short", year: "numeric" }) : "";
const fmtAgo = (t) => {
  const s = (Date.now() / 1000 - t), rtf = new Intl.RelativeTimeFormat("fr", { numeric: "auto" });
  if (s < 60) return "à l'instant"; if (s < 3600) return rtf.format(-Math.round(s / 60), "minute");
  if (s < 86400) return rtf.format(-Math.round(s / 3600), "hour"); return rtf.format(-Math.round(s / 86400), "day");
};
const hue = (str) => [...String(str)].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 360, 7);
const genArt = (seed) => { const h = hue(seed); return `linear-gradient(135deg, hsl(${h} 70% 45%), hsl(${(h + 60) % 360} 75% 35%))`; };
const isUrl = (s) => /^(https?:\/\/|www\.|youtu\.be\/|(m\.|music\.)?youtube\.com\/)/i.test(s.trim());
const guessTags = (title) => {
  const clean = String(title || "").replace(/\s*[\(\[](official|officiel|clip|lyrics?|paroles|audio|video|vid[ée]o|music video|visualizer|hd|4k|hq)[^\)\]]*[\)\]]/gi, "").trim();
  const m = clean.match(/^(.+?)\s+[-–—|]\s+(.+)$/);
  return m ? { artist: m[1].trim(), title: m[2].trim() } : { artist: "", title: clean };
};

/* ───────────── API ───────────── */
async function api(path, { method = "GET", body } = {}) {
  const write = method !== "GET";
  const r = await fetch(path, { method, headers: write ? { "Content-Type": "application/json" } : {},
    body: write ? JSON.stringify(body ?? {}) : undefined });
  const d = await r.json().catch(() => ({}));
  if (r.status === 404 && !d.error && path.startsWith("/api/"))   // new interface, older engine still running
    throw new Error("Cette fonction n'est pas encore active : quitte complètement Moonjor (clic droit sur son icône près de l'horloge → Quitter Moonjor), puis relance-le.");
  if (!r.ok) throw new Error(d.error || `Erreur ${r.status}`);
  return d;
}

/* ───────────── State ───────────── */
const FORMATS = [
  { id: "mp3", label: "MP3", q: [["320", "320 kbps"], ["256", "256 kbps"], ["192", "192 kbps"], ["128", "128 kbps"]] },
  { id: "m4a", label: "M4A", q: [["320", "320 kbps"], ["256", "256 kbps"], ["192", "192 kbps"], ["128", "128 kbps"]] },
  { id: "opus", label: "OPUS", q: [["192", "192 kbps"], ["160", "160 kbps"], ["128", "128 kbps"], ["96", "96 kbps"]] },
  { id: "flac", label: "FLAC", q: [["0", "Sans perte"]] },
  { id: "wav", label: "WAV", q: [["0", "PCM non compressé"]] },
  { sep: true },
  { id: "mp4", label: "MP4", video: true, q: [["2160", "4K · 2160p"], ["1440", "1440p"], ["1080", "1080p"], ["720", "720p"], ["480", "480p"], ["360", "360p"]] },
];
const ACCENTS = { violet: ["#b7a4ff", "Clair de lune"], ocean: ["#8cc8ff", "Océan"], sunset: ["#ffab8a", "Couchant"], mint: ["#7ee2b8", "Menthe"], gold: ["#f3cd78", "Or"], ice: ["#c9d3ff", "Glace"] };
const TEMPLATES = [
  ["Artiste - Titre", "%(artist,uploader)s - %(track,title)s"],
  ["Titre seul", "%(track,title)s"],
  ["Artiste / Titre", "%(artist,uploader)s/%(track,title)s"],
  ["Date - Titre", "%(upload_date>%Y-%m-%d)s - %(title)s"],
  ["Titre [ID]", "%(title)s [%(id)s]"],
];
const ADV_KEYS = ["embed_thumbnail", "square_cover", "embed_metadata", "normalize", "sponsorblock", "split_chapters", "lyrics"];

const S = {
  settings: {}, jobs: [], prevStatus: {}, queueFilter: "all", lib: [], libDirty: true,
  libView: (() => { try { return localStorage.getItem("mj.libView") || "list"; } catch { return "list"; } })(), current: null, view: "home",
};

/* ───────────── Toasts & modal ───────────── */
function toast(title, msg = "", type = "", img = "") {
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.innerHTML = `${img ? `<img src="${esc(img)}" alt="">` : `<div class="ti">${ico(type === "ok" ? "check" : type === "bad" ? "alert" : "sparkles")}</div>`}<div><b>${esc(title)}</b>${msg ? `<small>${esc(msg)}</small>` : ""}</div>`;
  $("#toasts").append(el);
  const kill = () => { el.classList.add("out"); setTimeout(() => el.remove(), 300); };
  el.onclick = kill;
  setTimeout(kill, type === "bad" ? 6500 : 3800);
}
function openModal(html, cls = "") {
  const card = $("#modal-card");
  card.className = `modal-card ${cls}`;
  card.innerHTML = html;
  $("#modal").hidden = false;
  return card;
}
function closeModal() { $("#modal").hidden = true; $("#modal-card").innerHTML = ""; }
$("#modal").addEventListener("mousedown", (e) => { if (e.target.id === "modal") closeModal(); });
function confirmBox(title, text, okLabel = "Confirmer") {
  return new Promise((res) => {
    const c = openModal(`<h4>${esc(title)}</h4><p>${esc(text)}</p><div class="actions"><button class="btn ghost" data-r="0">Annuler</button><button class="btn primary" data-r="1">${esc(okLabel)}</button></div>`, "confirm");
    c.onclick = (e) => { const b = e.target.closest("[data-r]"); if (b) { closeModal(); res(b.dataset.r === "1"); } };
  });
}
function previewVideo(item) {
  openModal(`<div class="frame"><iframe src="https://www.youtube-nocookie.com/embed/${esc(item.id)}?autoplay=1&rel=0" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe></div>
    <div class="mfoot"><div><b>${esc(item.title)}</b><small>${esc(item.channel || "")}</small></div>
    <button class="btn ghost" data-m="info">${ico("eye")} Détails</button><button class="btn primary" data-m="dl">${ico("download")} Télécharger</button></div>`).onclick = (e) => {
    const b = e.target.closest("[data-m]"); if (!b) return;
    closeModal();
    if (b.dataset.m === "dl") enqueue([item]); else loadInfo(item.url);
  };
  pause();
}

/* ───────────── Navigation ───────────── */
function go(view) {
  S.view = view;
  $$(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.view === view));
  $$(".view").forEach((v) => v.classList.toggle("active", v.id === `view-${view}`));
  $("#main").scrollTop = 0;
  if (view === "library") loadLibrary();
  if (view === "history") loadHistory();
  if (view === "queue") renderQueue(true);
  if (view === "studio") loadStudio();
}
$$(".nav-item").forEach((b) => b.addEventListener("click", () => go(b.dataset.view)));

/* ───────────── Format bar ───────────── */
function renderFormatBar() {
  const seg = $("#fmt-seg");
  seg.innerHTML = `<span class="pill"></span>` + FORMATS.map((f) => f.sep ? `<span class="sep"></span>` : `<button type="button" data-f="${f.id}" class="${f.id === S.settings.format ? "active" : ""}">${f.label}</button>`).join("");
  const f = FORMATS.find((x) => x.id === S.settings.format) || FORMATS[0];
  const sel = $("#quality-sel");
  sel.innerHTML = f.q.map(([v, l]) => `<option value="${v}">${l}</option>`).join("");
  if (!f.q.some(([v]) => v === String(S.settings.quality))) S.settings.quality = f.q[0][0];
  sel.value = String(S.settings.quality);
  sel.disabled = f.q.length === 1;
  requestAnimationFrame(movePill);
}
function movePill() {
  const a = $("#fmt-seg button.active"), p = $("#fmt-seg .pill");
  if (a && p) { p.style.left = a.offsetLeft + "px"; p.style.width = a.offsetWidth + "px"; }
}
$("#fmt-seg").addEventListener("click", (e) => {
  const b = e.target.closest("button[data-f]"); if (!b) return;
  S.settings.format = b.dataset.f;
  const f = FORMATS.find((x) => x.id === b.dataset.f);
  S.settings.quality = f.q[0][0];
  renderFormatBar();
  saveSettings({ format: S.settings.format, quality: S.settings.quality });
  refreshDlLabels();
});
$("#quality-sel").addEventListener("change", (e) => { S.settings.quality = e.target.value; saveSettings({ quality: e.target.value }); refreshDlLabels(); });
$("#adv-toggle").addEventListener("click", (e) => { const a = $("#advanced"); a.hidden = !a.hidden; e.currentTarget.classList.toggle("on", !a.hidden); });
$$("[data-opt]").forEach((i) => i.addEventListener("change", () => saveSettings({ [i.dataset.opt]: i.checked })));
const fmtLabel = () => {
  const f = FORMATS.find((x) => x.id === S.settings.format) || FORMATS[0];
  const q = f.q.find(([v]) => v === String(S.settings.quality));
  return `${f.label}${q && f.q.length > 1 ? " · " + q[1] : ""}`;
};
function refreshDlLabels() { $$(".fmt-label").forEach((e) => (e.textContent = fmtLabel())); }
window.addEventListener("resize", movePill);

/* ───────────── Omnibox ───────────── */
const omni = $("#omni");
omni.addEventListener("input", () => {
  const u = isUrl(omni.value);
  $("#omnibox").classList.toggle("is-url", u);
  $("#omni-go span").textContent = u ? "Analyser" : "Rechercher";
});
$("#omnibox").addEventListener("submit", (e) => {
  e.preventDefault();
  const v = omni.value.trim(); if (!v) return omni.focus();
  if (extractUrls(v).length > 1) return importText(v, "barre de recherche");
  isUrl(v) ? loadInfo(v) : doSearch(v);
});
$("#paste-btn").addEventListener("click", async () => {
  try { const t = (await navigator.clipboard.readText()).trim(); if (t) { omni.value = t; omni.dispatchEvent(new Event("input")); $("#omnibox").requestSubmit(); } }
  catch { toast("Presse-papier inaccessible", "Colle le lien avec Ctrl+V", "bad"); }
});
function setBusy(on) {
  const b = $("#omni-go");
  b.disabled = on;
  b.querySelector(".spin")?.remove();
  b.querySelector("svg").style.display = on ? "none" : "";
  if (on) b.insertAdjacentHTML("beforeend", '<i class="spin"></i>');
}

const results = $("#home-results");
function skeleton(n = 8) {
  return `<div class="grid">${Array.from({ length: n }, (_, i) => `<div class="skel" style="animation-delay:${i * 40}ms"><div class="s-thumb shimmer"></div><div class="s-line shimmer"></div><div class="s-line shimmer"></div></div>`).join("")}</div>`;
}
const compact = (on) => $("#view-home").classList.toggle("compact", on);
function renderHomeEmpty() {
  compact(false);
  const sugg = ["Lofi hip hop", "Daft Punk", "Hits 2026", "Jazz chill", "Rap FR", "Synthwave", "Piano relax", "Afrobeats"];
  const feats = [
    ["layers", "Playlists entières", "Colle un lien de playlist et choisis les titres."],
    ["image", "Pochette & tags", "Cover carrée, artiste, titre et album intégrés."],
    ["scissors", "Découpe", "Ne garde qu'un extrait avec la double glissière."],
    ["gauge", "Volume normalisé", "Tous tes titres au même niveau sonore."],
    ["zap", "Téléchargements parallèles", "Jusqu'à 8 en même temps, suivis en direct."],
    ["sliders", "Studio", "Importe tes fichiers et remasterise leur son."],
  ];
  results.innerHTML = `<div class="suggest empty"><small>Idées de recherche</small>
    <div class="chips">${sugg.map((s) => `<button class="chip" data-q="${esc(s)}">${ico("search")} ${esc(s)}</button>`).join("")}</div></div>
    <div class="features">${feats.map(([i, t, d], k) => `<div class="feature" style="animation-delay:${k * 60}ms"><div class="fi">${ico(i)}</div><b>${t}</b><small>${d}</small></div>`).join("")}</div>`;
}
results.addEventListener("click", (e) => {
  const q = e.target.closest("[data-q]");
  if (q) { omni.value = q.dataset.q; omni.dispatchEvent(new Event("input")); doSearch(q.dataset.q); }
});

/* Search */
let searchToken = 0;
async function doSearch(q) {
  const tok = ++searchToken;
  compact(true);
  results.innerHTML = `<div class="section-title"><h3>Recherche…</h3></div>` + skeleton();
  setBusy(true);
  try {
    const items = await api(`/api/search?q=${encodeURIComponent(q)}`);
    if (tok !== searchToken) return;
    S.results = items;
    if (!items.length) {
      results.innerHTML = `<div class="empty"><div class="big">${ico("search")}</div><h4>Aucun résultat</h4><p>Essaie avec d'autres mots-clés.</p></div>`;
      return;
    }
    results.innerHTML = `<div class="section-title"><h3>Résultats pour « ${esc(q)} »</h3><small>${items.length} vidéos</small></div>
      <div class="grid" id="res-grid">${items.map((it, i) => cardHTML(it, i)).join("")}</div>`;
  } catch (err) {
    if (tok !== searchToken) return;
    results.innerHTML = errorHTML("La recherche a échoué", err.message);
  } finally { if (tok === searchToken) setBusy(false); }
}
const errorHTML = (t, m) => `<div class="empty"><div class="big" style="color:var(--bad)">${ico("alert")}</div><h4>${esc(t)}</h4><p>${esc(m)}</p></div>`;
const cardHTML = (it, i) => `
  <article class="card-v" data-i="${i}" style="animation-delay:${Math.min(i, 12) * 35}ms">
    <div class="thumb"><img src="${esc(it.thumbnail)}" alt="" loading="lazy">${it.duration ? `<span class="dur">${fmtDur(it.duration)}</span>` : ""}
      <div class="overlay">
        <button class="round" data-a="preview" title="Aperçu">${ico("play")}</button>
        <button class="round go" data-a="dl" title="Télécharger (${fmtLabel()})">${ico("download")}</button>
        <button class="round" data-a="info" title="Options & détails">${ico("sliders")}</button>
      </div>
    </div>
    <div class="body"><div class="title" title="${esc(it.title)}">${esc(it.title)}</div>
      <div class="meta"><span>${esc(it.channel)}</span>${it.views ? `<span>· ${fmtNum(it.views)} vues</span>` : ""}</div></div>
  </article>`;
results.addEventListener("click", (e) => {
  const card = e.target.closest(".card-v"); if (!card || !S.results) return;
  const it = S.results[+card.dataset.i];
  const a = e.target.closest("[data-a]")?.dataset.a;
  if (a === "dl") { enqueue([it]); card.classList.add("queued"); }
  else if (a === "preview") previewVideo(it);
  else if (a === "info" || e.target.closest(".title")) loadInfo(it.url);
});

/* Info (video / playlist) */
async function loadInfo(url) {
  if (S.view !== "home") go("home");
  const tok = ++searchToken;
  compact(true);
  results.innerHTML = `<div class="detail"><div class="inner"><div class="art shimmer"></div><div><div class="s-line shimmer" style="height:14px;width:30%;border-radius:6px"></div><div class="s-line shimmer" style="height:28px;width:80%;margin:14px 0;border-radius:8px"></div><div class="s-line shimmer" style="height:14px;width:50%;border-radius:6px"></div></div></div></div>`;
  setBusy(true);
  try {
    const info = await api("/api/info", { method: "POST", body: { url } });
    if (tok !== searchToken) return;
    info.type === "playlist" ? renderPlaylist(info) : renderDetail(info);
  } catch (err) {
    if (tok === searchToken) results.innerHTML = errorHTML("Impossible de lire ce lien", err.message);
  } finally { if (tok === searchToken) setBusy(false); }
}

function renderDetail(v) {
  const g = guessTags(v.title);
  const dur = v.duration || 0;
  results.innerHTML = `
  <div class="detail">
    <div class="backdrop" style="background-image:url('${esc(v.thumbnail)}')"></div>
    <div class="inner">
      <div>
        <div class="art"><img src="${esc(v.thumbnail)}" alt=""><button data-a="preview"><span class="round go">${ico("play")}</span></button></div>
        ${v.description ? `<p style="color:var(--dim);font-size:12.5px;margin-top:14px;white-space:pre-line;max-height:120px;overflow:hidden;mask-image:linear-gradient(#000 60%,transparent)">${esc(v.description)}</p>` : ""}
      </div>
      <div>
        <div class="kicker">${v.track ? "Titre · YouTube Music" : "Vidéo"}</div>
        <h3>${esc(v.title)}</h3>
        <div class="stats">
          <span>${ico("user")} ${esc(v.channel)}</span>
          ${dur ? `<span>${ico("clock")} ${fmtDur(dur)}</span>` : ""}
          ${v.views ? `<span>${ico("eye")} ${fmtNum(v.views)} vues</span>` : ""}
          ${v.likes ? `<span>${ico("heart")} ${fmtNum(v.likes)}</span>` : ""}
          ${v.upload_date ? `<span>${ico("calendar")} ${fmtDay(v.upload_date)}</span>` : ""}
        </div>
        <div class="tag-grid">
          <div class="field"><label>${ico("music")} Titre</label><input class="input" id="t-title" placeholder="${esc(v.track || g.title)}"></div>
          <div class="field"><label>${ico("user")} Artiste</label><input class="input" id="t-artist" placeholder="${esc(v.artist || g.artist || v.channel)}"></div>
          <div class="field"><label>${ico("layers")} Album</label><input class="input" id="t-album" placeholder="${esc(v.album || "—")}"></div>
        </div>
        ${dur ? `<div class="trim">
          <div class="trim-head"><span>${ico("scissors")} Découper l'extrait</span><b id="trim-lbl">${fmtDur(0)} → ${fmtDur(dur)}</b></div>
          <div class="dual"><div class="track"></div><div class="sel" id="trim-sel"></div>
            <input type="range" id="trim-a" min="0" max="${dur}" value="0" step="1"><input type="range" id="trim-b" min="0" max="${dur}" value="${dur}" step="1"></div>
          ${v.chapters?.length ? `<div class="chapters">${v.chapters.map((c, i) => `<button data-ch="${i}">${fmtDur(c.start)} · ${esc(c.title)}</button>`).join("")}</div>` : ""}
        </div>` : ""}
        <div class="dl-row">
          <button class="btn primary lg" data-a="dl">${ico("download")} Télécharger <span class="fmt-label" style="opacity:.75;font-weight:500">${fmtLabel()}</span></button>
          <button class="btn ghost lg" data-a="back">${ico("arrow-left")} Retour</button>
          <a class="icon-btn" href="${esc(v.url)}" target="_blank" rel="noopener" title="Ouvrir sur YouTube">${ico("external")}</a>
        </div>
      </div>
    </div>
  </div>`;

  const a = $("#trim-a"), b = $("#trim-b");
  const upd = () => {
    if (!a) return;
    let x = +a.value, y = +b.value;
    if (x > y - 1) { if (document.activeElement === a) a.value = x = y - 1; else b.value = y = x + 1; }
    $("#trim-sel").style.left = (x / dur * 100) + "%";
    $("#trim-sel").style.width = ((y - x) / dur * 100) + "%";
    $("#trim-lbl").textContent = `${fmtDur(x)} → ${fmtDur(y)}  (${fmtDur(y - x)})`;
  };
  a?.addEventListener("input", upd); b?.addEventListener("input", upd); upd();

  $(".detail").addEventListener("click", (e) => {
    const ch = e.target.closest("[data-ch]");
    if (ch) {
      const i = +ch.dataset.ch, c = v.chapters;
      a.value = Math.floor(c[i].start); b.value = Math.ceil(c[i + 1]?.start ?? dur);
      $("#t-title").value = c[i].title; upd(); return;
    }
    const act = e.target.closest("[data-a]")?.dataset.a;
    if (act === "preview") previewVideo(v);
    if (act === "back") S.results ? (results.innerHTML = `<div class="section-title"><h3>Résultats</h3></div><div class="grid">${S.results.map(cardHTML).join("")}</div>`) : renderHomeEmpty();
    if (act === "dl") {
      const opts = { tags: { title: $("#t-title").value.trim(), artist: $("#t-artist").value.trim(), album: $("#t-album").value.trim() } };
      if (a && (+a.value > 0 || +b.value < dur)) { opts.start = +a.value; opts.end = +b.value; }
      enqueue([{ ...v, options: opts }]);
      const btn = e.target.closest("[data-a]");
      btn.innerHTML = `${ico("check")} Ajouté à la file`;
      setTimeout(() => { btn.innerHTML = `${ico("download")} Télécharger <span class="fmt-label" style="opacity:.75;font-weight:500">${fmtLabel()}</span>`; }, 2200);
    }
  });
}

function renderPlaylist(p) {
  const sel = new Set(p.entries.map((_, i) => i));
  results.innerHTML = `
    <div class="pl-head">
      <div class="pl-cover" style="background-image:url('${esc(p.thumbnail)}')"></div>
      <div class="pl-info">
        <div class="kicker" style="color:var(--a1);font-weight:700;font-size:12px;letter-spacing:.08em;text-transform:uppercase">Playlist · ${p.count} titres</div>
        <h3>${esc(p.title)}</h3>
        <div class="stats"><span>${ico("user")} ${esc(p.channel || "YouTube")}</span><span>${ico("clock")} ${fmtDur(p.entries.reduce((s, e) => s + (e.duration || 0), 0))}</span></div>
        <div class="pl-tools">
          <button class="btn primary lg" id="pl-dl">${ico("download")} <span id="pl-count">Télécharger ${sel.size} titres</span></button>
          <button class="btn ghost" id="pl-all"><span class="check on">${ico("check")}</span> Tout</button>
          <div class="mini-search">${ico("search")}<input id="pl-filter" placeholder="Filtrer la playlist…"></div>
          <span class="fmt-label" style="color:var(--dim)">${fmtLabel()}</span>
        </div>
      </div>
    </div>
    <div class="tracks" id="tracks">${p.entries.map((t, i) => `
      <div class="trk on" data-i="${i}" style="animation-delay:${Math.min(i, 20) * 20}ms">
        <span class="check">${ico("check")}</span><span class="n">${i + 1}</span>
        <img src="${esc(t.thumbnail)}" alt="" loading="lazy" data-pv="${i}" title="Aperçu">
        <div class="t"><b>${esc(t.title)}</b><small>${esc(t.channel)}</small></div><span class="d">${fmtDur(t.duration)}</span>
      </div>`).join("")}</div>`;

  const sync = () => {
    $("#pl-count").textContent = sel.size ? `Télécharger ${sel.size} titre${sel.size > 1 ? "s" : ""}` : "Aucun titre sélectionné";
    $("#pl-dl").disabled = !sel.size;
    $("#pl-all .check").classList.toggle("on", sel.size === p.entries.length);
  };
  $("#tracks").addEventListener("click", (e) => {
    const pv = e.target.closest("[data-pv]");
    if (pv) return previewVideo(p.entries[+pv.dataset.pv]);
    const row = e.target.closest(".trk"); if (!row) return;
    const i = +row.dataset.i;
    sel.has(i) ? sel.delete(i) : sel.add(i);
    row.classList.toggle("on", sel.has(i)); row.classList.toggle("off", !sel.has(i));
    sync();
  });
  $("#pl-all").onclick = () => {
    const all = sel.size !== p.entries.length;
    $$(".trk").forEach((r) => { const i = +r.dataset.i; if (r.style.display === "none") return; all ? sel.add(i) : sel.delete(i); r.classList.toggle("on", all); r.classList.toggle("off", !all); });
    sync();
  };
  $("#pl-filter").oninput = (e) => {
    const q = e.target.value.toLowerCase();
    $$(".trk").forEach((r) => { r.style.display = p.entries[+r.dataset.i].title.toLowerCase().includes(q) ? "" : "none"; });
  };
  $("#pl-dl").onclick = () => {
    const items = [...sel].sort((a, b) => a - b).map((i) => ({ ...p.entries[i], options: { playlist_title: p.title } }));
    enqueue(items);
  };
}

/* ───────────── Downloads ───────────── */
async function enqueue(items) {
  const options = { format: S.settings.format, quality: S.settings.quality };
  ADV_KEYS.forEach((k) => (options[k] = !!S.settings[k]));
  try {
    const r = await api("/api/download", { method: "POST", body: { items, options } });
    const n = r.jobs.length;
    toast(n > 1 ? `${n} titres ajoutés` : "Ajouté à la file", n > 1 ? fmtLabel() : `${items[0].title} · ${fmtLabel()}`, "", n === 1 ? items[0].thumbnail : "");
    const badge = $("#queue-badge"); badge.animate([{ transform: "scale(1.5)" }, { transform: "scale(1)" }], { duration: 400, easing: "cubic-bezier(.22,1,.36,1)" });
  } catch (err) { toast("Échec de l'ajout", err.message, "bad"); }
}

function connectEvents() {
  const es = new EventSource("/api/events");
  es.onmessage = (e) => {
    S.jobs = JSON.parse(e.data);
    for (const j of S.jobs) {
      const prev = S.prevStatus[j.id];
      if (prev && prev !== j.status) {
        const rm = j.kind === "remaster";
        if (j.status === "done") { toast(rm ? "Remaster terminé" : "Téléchargement terminé", rm ? (j.filepath || "").split(/[\\/]/).pop() : j.title, "ok", rm ? "" : j.thumbnail); S.libDirty = true; if (S.view === "library") loadLibrary(); if (S.view === "studio") loadStudio(); }
        if (j.status === "error") toast(rm ? "Échec du remaster" : "Échec du téléchargement", j.error || j.title, "bad");
      }
      S.prevStatus[j.id] = j.status;
    }
    renderQueue();
    renderSide();
  };
  es.onerror = () => { es.close(); setTimeout(connectEvents, 2000); };
}

const ACTIVE = ["queued", "downloading", "processing"];
function renderSide() {
  const act = S.jobs.filter((j) => ACTIVE.includes(j.status));
  const running = act.filter((j) => j.status !== "queued");
  const badge = $("#queue-badge");
  badge.hidden = !act.length; badge.textContent = act.length;
  const avg = running.length ? running.reduce((s, j) => s + (j.progress || 0), 0) / running.length : 0;
  $("#ring-fg").style.strokeDashoffset = 97.4 * (1 - avg / 100);
  $("#ring-val").textContent = act.length || (S.jobs.some((j) => j.status === "done") ? "✓" : "0");
  $("#stat-active").textContent = act.length ? `${running.length} en cours` : "Aucun téléchargement";
  $("#stat-sub").textContent = act.length ? `${act.length - running.length} en attente · ${Math.round(avg)}%` : `${S.jobs.filter((j) => j.status === "done").length} terminé(s) cette session`;
  document.title = running.length ? `(${Math.round(avg)}%) Moonjor` : "Moonjor";
  $$("#queue-tabs .tab").forEach((t) => {
    const n = S.jobs.filter(filters[t.dataset.f]).length;
    t.innerHTML = `${t.textContent.replace(/\s*\d+$/, "")}${n ? ` <em>${n}</em>` : ""}`;
  });
}
const filters = { all: () => true, active: (j) => ACTIVE.includes(j.status), done: (j) => j.status === "done", error: (j) => ["error", "cancelled"].includes(j.status) };
$("#queue-tabs").addEventListener("click", (e) => {
  const t = e.target.closest(".tab"); if (!t) return;
  S.queueFilter = t.dataset.f;
  $$("#queue-tabs .tab").forEach((x) => x.classList.toggle("active", x === t));
  renderQueue(true);
});

const STATUS_LABEL = { queued: "En attente", downloading: "Téléchargement", processing: "Traitement", done: "Terminé", error: "Erreur", cancelled: "Annulé" };
function jobInner(j) {
  const audio = j.filepath && !/\.(mp4|webm|mkv)$/i.test(j.filepath);
  const btns = ACTIVE.includes(j.status)
    ? `<button class="icon-btn" data-j="cancel" title="Annuler">${ico("x")}</button>`
    : j.status === "done"
      ? `${j.filepath ? `<button class="icon-btn" data-j="play" title="Lire">${ico(audio ? "play" : "film")}</button><button class="icon-btn" data-j="reveal" title="Afficher dans le dossier">${ico("folder")}</button>` : ""}`
      : `<button class="icon-btn" data-j="retry" title="Réessayer">${ico("retry")}</button>${j.status === "error" ? `<button class="icon-btn" data-j="report" title="Signaler ce problème">${ico("alert")}</button>` : ""}`;
  const pct = j.status === "done" ? 100 : j.progress || 0;
  return `<div class="jt" style="background-image:url('${esc(j.thumbnail)}')"><span class="fmt">${esc(j.format || "")}</span></div>
    <div class="info"><b title="${esc(j.title)}">${esc(j.title)}</b><small>${esc(j.channel || j.url)}</small>
      <div class="bar"><i style="width:${pct}%"></i></div>
      <div class="line"><span class="st">${esc(j.stage || STATUS_LABEL[j.status])}</span>
        ${j.status === "downloading" ? `<span>${pct.toFixed(0)}%</span>${j.speed ? `<span>${fmtBytes(j.speed)}/s</span>` : ""}${j.eta != null ? `<span>reste ${fmtDur(j.eta)}</span>` : ""}${j.size ? `<span>${fmtBytes(j.size)}</span>` : ""}` : ""}
        ${j.status === "done" && j.duration ? `<span>${fmtDur(j.duration)}</span>` : ""}
        ${j.status === "done" && (j.lyrics === "synced" || j.lyrics === "plain") ? `<span class="lyr-badge">♪ Paroles${j.lyrics === "synced" ? " synchronisées" : ""}</span>` : ""}
      </div>
      ${j.error ? `<div class="err">${esc(j.error)}</div>` : ""}
    </div>
    <div class="jb">${btns}</div>`;
}
const jobEls = new Map();
function renderQueue(full = false) {
  const list = $("#queue-list");
  const jobs = S.jobs.filter(filters[S.queueFilter]);
  $("#queue-sub").textContent = S.jobs.length ? `${S.jobs.length} élément(s) · mise à jour en direct` : "Suivi en temps réel";
  if (full) { list.innerHTML = ""; jobEls.clear(); }
  if (!jobs.length) {
    list.innerHTML = `<div class="empty"><div class="big">${ico("download")}</div><h4>Rien par ici</h4><p>Les téléchargements apparaîtront ici avec leur progression.</p><br><button class="btn primary" onclick="go('home')">${ico("search")} Trouver de la musique</button></div>`;
    jobEls.clear(); return;
  }
  list.querySelector(".empty")?.remove();
  const keep = new Set(jobs.map((j) => j.id));
  for (const [id, el] of jobEls) if (!keep.has(id)) { el.remove(); jobEls.delete(id); }
  let prev = null;
  for (const j of jobs) {
    let el = jobEls.get(j.id);
    const html = jobInner(j);
    if (!el) {
      el = document.createElement("div");
      el.dataset.id = j.id;
      jobEls.set(j.id, el);
      prev ? prev.after(el) : list.prepend(el);
    }
    el.className = `job ${j.status}`;
    if (el._html !== html) { el.innerHTML = html; el._html = html; }
    prev = el;
  }
}
$("#queue-list").addEventListener("click", async (e) => {
  const b = e.target.closest("[data-j]"); if (!b) return;
  const id = b.closest(".job").dataset.id, j = S.jobs.find((x) => x.id === id);
  const act = b.dataset.j;
  if (act === "cancel") api(`/api/jobs/${id}/cancel`, { method: "POST" });
  if (act === "retry") api(`/api/jobs/${id}/retry`, { method: "POST" });
  if (act === "report") openReport(id);
  if (act === "reveal") api("/api/open", { method: "POST", body: { path: j.filepath } }).catch((err) => toast("Impossible d'ouvrir", err.message, "bad"));
  if (act === "play") playFile({ path: j.filepath, title: j.title, artist: j.channel, thumbnail: j.thumbnail, video: /\.(mp4|webm|mkv)$/i.test(j.filepath) });
});
$("#clear-queue").onclick = () => api("/api/jobs/clear", { method: "POST" });
$("#open-folder").onclick = () => api("/api/open", { method: "POST", body: {} }).catch((err) => toast("Impossible d'ouvrir le dossier", err.message, "bad"));

/* ───────────── Library ───────────── */
async function loadLibrary() {
  const box = $("#lib-list");
  if (S.libDirty || !S.lib.length) {
    if (!S.lib.length) box.innerHTML = skeleton(10).replace('class="grid"', 'class="grid" style="grid-column:1/-1"');
    try { S.lib = await api("/api/library"); S.libDirty = false; } catch (err) { box.innerHTML = errorHTML("Bibliothèque illisible", err.message); return; }
  }
  renderLibrary();
}
function libItems() {
  const q = $("#lib-filter").value.toLowerCase(), sort = $("#lib-sort").value;
  let items = S.lib.filter((t) => `${t.title} ${t.artist} ${t.folder}`.toLowerCase().includes(q));
  const by = { date: (a, b) => b.mtime - a.mtime, title: (a, b) => a.title.localeCompare(b.title), artist: (a, b) => a.artist.localeCompare(b.artist), size: (a, b) => b.size - a.size };
  return items.sort(by[sort]);
}
window.imgFallback = (img) => {
  const fb = img.dataset.fb;
  if (fb && !img.dataset.used) { img.dataset.used = 1; img.src = fb; } else img.remove();
};
function coverHTML(t, extra = "") {
  const src = t.video ? t.thumbnail : `/api/cover?path=${encodeURIComponent(t.path)}&v=${S.coverBust || 0}`;
  return `<div class="cov" style="background:${genArt(t.title)}"><div class="gen">${ico(t.video ? "film" : "music")}</div>
    ${src ? `<img src="${esc(src)}" data-fb="${t.video ? "" : esc(t.thumbnail || "")}" alt="" loading="lazy" onerror="imgFallback(this)">` : ""}${extra}</div>`;
}
function renderLibrary() {
  const box = $("#lib-list"), items = libItems();
  box.className = `lib-grid ${S.libView === "list" ? "list" : ""}`;
  $("#lib-view").innerHTML = ico(S.libView === "list" ? "grid" : "list");
  const total = S.lib.reduce((s, t) => s + t.size, 0);
  $("#lib-sub").textContent = S.lib.length ? `${S.lib.length} fichier${S.lib.length > 1 ? "s" : ""} · ${fmtBytes(total)} · ${S.settings.output_dir}` : "Tes musiques téléchargées";
  if (!items.length) {
    box.innerHTML = `<div class="empty" style="grid-column:1/-1"><div class="big">${ico("library")}</div><h4>${S.lib.length ? "Aucun résultat" : "Ta bibliothèque est vide"}</h4><p>${S.lib.length ? "Essaie un autre filtre." : "Télécharge ton premier titre pour le retrouver ici."}</p></div>`;
    return;
  }
  box.innerHTML = items.map((t, i) => `
    <div class="lt ${S.current?.path === t.path ? "playing" : ""} ${audio.paused ? "paused" : ""}" data-i="${i}" style="animation-delay:${Math.min(i, 24) * 22}ms">
      ${coverHTML(t, `<button class="play-fab" tabindex="-1">${ico(S.current?.path === t.path && !audio.paused ? "pause" : "play")}</button>`)}
      <span class="ext ${["flac", "wav"].includes(t.ext) ? "hq" : ""}">${esc(t.ext)}</span>
      <div class="meta-wrap" style="min-width:0"><b>${S.current?.path === t.path ? `<span class="eq"><i></i><i></i><i></i></span>` : ""}${esc(t.title)}</b><small>${t.remaster ? `<span class="rm-tag">Remaster</span> · ` : ""}${esc(t.artist || t.folder || "—")} · ${fmtBytes(t.size)}</small></div>
      <div class="more"><button class="icon-btn" data-more="${i}">${ico("more")}</button></div>
    </div>`).join("");
}
$("#lib-list").addEventListener("click", (e) => {
  const items = libItems();
  const m = e.target.closest("[data-more]");
  if (m) return libMenu(items[+m.dataset.more]);
  const tile = e.target.closest(".lt"); if (!tile) return;
  const i = +tile.dataset.i, t = items[i];
  if (S.current?.path === t.path && !t.video) return togglePlay();
  playFile(t, items.filter((x) => !x.video), items.filter((x) => !x.video).indexOf(t));
});
function libMenu(t) {
  const c = openModal(`<h4>${esc(t.title)}</h4><p>${esc(t.rel)} · ${fmtBytes(t.size)}</p>
    <div class="actions" style="justify-content:stretch;flex-direction:column;align-items:stretch">
      <button class="btn ghost" data-x="play">${ico("play")} Lire</button>
      ${t.video || t.ext === "wav" ? "" : `<button class="btn ghost" data-x="tags">${ico("tag")} Modifier les tags et la pochette</button>`}
      <button class="btn ghost" data-x="reveal">${ico("folder")} Afficher dans le dossier</button>
      <a class="btn ghost" href="/api/file?dl=1&path=${encodeURIComponent(t.path)}" download>${ico("save")} Enregistrer une copie…</a>
      <button class="btn ghost danger" data-x="del">${ico("trash")} Supprimer le fichier</button>
    </div>`, "confirm");
  c.onclick = async (e) => {
    const x = e.target.closest("[data-x]")?.dataset.x; if (!x) return;
    closeModal();
    if (x === "play") playFile(t);
    if (x === "tags") return openTagEditor(t);
    if (x === "reveal") api("/api/open", { method: "POST", body: { path: t.path } }).catch((err) => toast("Erreur", err.message, "bad"));
    if (x === "del" && await confirmBox("Supprimer ce fichier ?", `« ${t.title} » sera définitivement supprimé du disque.`, "Supprimer")) {
      releaseIfPlaying(t.path);
      try { await api("/api/file", { method: "DELETE", body: { path: t.path } }); S.lib = S.lib.filter((y) => y.path !== t.path); renderLibrary(); toast("Fichier supprimé", t.title, "ok"); }
      catch (err) { toast("Suppression impossible", err.message, "bad"); }
    }
  };
}
$("#lib-filter").addEventListener("input", renderLibrary);
$("#lib-sort").addEventListener("change", renderLibrary);
$("#lib-view").onclick = () => { S.libView = S.libView === "list" ? "grid" : "list"; try { localStorage.setItem("mj.libView", S.libView); } catch {} renderLibrary(); };
$("#lib-play").onclick = () => { const l = libItems().filter((x) => !x.video); if (l.length) playFile(l[0], l, 0); };

/* A playing file is kept open by the player: Windows refuses to rename or delete it. */
function releaseIfPlaying(path) {
  if (S.current?.path !== path) return false;
  audio.pause(); audio.removeAttribute("src"); audio.load();
  S.current = null;
  $("#p-title").textContent = "Rien en lecture"; $("#p-artist").textContent = "";
  return true;
}

/* ───────────── Tag editor ───────────── */
async function openTagEditor(t) {
  let d;
  try { d = await api(`/api/tags?path=${encodeURIComponent(t.path)}`); }
  catch (err) { return toast("Tags illisibles", err.message, "bad"); }
  if (!d.editable) return toast("Format non modifiable", "Les tags des fichiers WAV et vidéo ne se modifient pas ici.", "bad");
  let cover = null;
  const field = (k, label, ph = "", cls = "") => `<div class="field ${cls}"><label for="te-${k}">${label}</label><input class="input" id="te-${k}" value="${esc(d[k])}" placeholder="${esc(ph)}"></div>`;
  const c = openModal(`<h4>Modifier les tags</h4><p>${esc(t.rel)}</p>
    <div class="te-grid">
      <div class="te-cover"><div class="cov" id="te-cov" style="background:${genArt(t.title)}">${ico("music")}${d.has_cover ? `<img src="/api/cover?path=${encodeURIComponent(t.path)}&v=${Date.now()}" alt="">` : ""}</div>
        <label class="btn ghost">${ico("image")} Changer la pochette<input type="file" id="te-file" accept="image/png,image/jpeg,image/webp" hidden></label>
        <small>Recadrée en carré automatiquement</small></div>
      <div class="te-fields">
        ${field("title", "Titre", "", "wide")}${field("artist", "Artiste", "", "wide")}${field("album", "Album", "", "wide")}
        ${field("date", "Année", "2026")}${field("tracknumber", "Piste", "1/12")}${field("genre", "Genre", "Pop, Rap, Électro…", "wide")}
      </div>
    </div>
    <label class="check-row"><input type="checkbox" id="te-rename" checked> Renommer le fichier en « Artiste - Titre »</label>
    <div class="actions"><button class="btn ghost" data-te="cancel">Annuler</button><button class="btn primary" data-te="save">${ico("check")} Enregistrer</button></div>`, "tageditor");
  $("#te-file").addEventListener("change", (e) => {
    const file = e.target.files[0]; if (!file) return;
    if (file.size > 15e6) return toast("Image trop lourde", "15 Mo maximum", "bad");
    const r = new FileReader();
    r.onload = () => { cover = r.result; $("#te-cov").querySelector("img")?.remove(); $("#te-cov").insertAdjacentHTML("beforeend", `<img src="${cover}" alt="">`); };
    r.readAsDataURL(file);
  });
  c.onclick = async (e) => {
    const a = e.target.closest("[data-te]")?.dataset.te; if (!a) return;
    if (a === "cancel") return closeModal();
    const fields = Object.fromEntries(["title", "artist", "album", "date", "tracknumber", "genre"].map((k) => [k, $(`#te-${k}`).value.trim()]));
    const rename = $("#te-rename").checked;
    const btn = e.target.closest("[data-te]"); btn.disabled = true;
    const wasPlaying = rename && releaseIfPlaying(t.path);
    try {
      const r = await api("/api/tags", { method: "POST", body: { path: t.path, fields, cover, rename } });
      S.coverBust = Date.now(); S.libDirty = true;
      closeModal();
      toast("Tags enregistrés", r.renamed ? `Fichier renommé : ${r.path.split(/[\\/]/).pop()}` : fields.title, "ok");
      if (S.current?.path === t.path) { S.current.title = fields.title || S.current.title; S.current.artist = fields.artist; $("#p-title").textContent = S.current.title; $("#p-artist").textContent = S.current.artist; setCover($("#p-cover"), S.current); }
      if (wasPlaying) toast("Lecture arrêtée", "Le fichier a été renommé : relance-le depuis la bibliothèque.");
      if (S.view === "library") loadLibrary();
    } catch (err) { btn.disabled = false; toast("Enregistrement impossible", err.message, "bad"); }
  };
}

/* ───────────── Import a list of links (paste, drop, .txt/.csv) ───────────── */
function extractUrls(text) {
  const found = String(text || "").match(/(?:https?:\/\/|www\.)[^\s"'<>,;|]+/gi) || [];
  const urls = found.map((u) => (u.startsWith("www.") ? "https://" + u : u).replace(/[).\]]+$/, ""));
  return [...new Set(urls)];
}
// A link copied while a Mix plays carries &list=RD…: in a list it means "this song", never the whole Mix
const linkKind = (u) => /\/playlist\?|[?&]list=/.test(u) && !/v=/.test(u) ? ["Playlist", "pl"]
  : /youtu\.?be|youtube\.com/.test(u) ? ["Vidéo", ""] : ["Autre site", ""];
function renderBatch(urls, source = "") {
  go("home"); compact(true);
  const sel = new Set(urls.map((_, i) => i));
  results.innerHTML = `<div class="section-title"><h3>${urls.length} liens à télécharger</h3><small>${esc(source)}</small></div>
    <div class="batch-tools"><button class="btn primary lg" id="batch-go">${ico("download")} <span id="batch-label">Tout télécharger (${urls.length})</span></button>
      <span class="fmt-label" style="color:var(--dim)">${fmtLabel()}</span><small style="color:var(--dim)">Les playlists sont ajoutées en entier.</small></div>
    <div class="batch" id="batch">${urls.map((u, i) => { const [k, cls] = linkKind(u); return `<div class="batch-row on" data-i="${i}"><span class="check on">${ico("check")}</span><code>${esc(u)}</code><span class="kind ${cls}">${k}</span></div>`; }).join("")}</div>`;
  const sync = () => { $("#batch-label").textContent = sel.size ? `Tout télécharger (${sel.size})` : "Aucun lien sélectionné"; $("#batch-go").disabled = !sel.size; };
  $("#batch").onclick = (e) => {
    const row = e.target.closest(".batch-row"); if (!row || $("#batch-go").dataset.busy) return;
    const i = +row.dataset.i;
    sel.has(i) ? sel.delete(i) : sel.add(i);
    row.classList.toggle("off", !sel.has(i)); row.querySelector(".check").classList.toggle("on", sel.has(i));
    sync();
  };
  $("#batch-go").onclick = async () => {
    const btn = $("#batch-go"); btn.disabled = true; btn.dataset.busy = 1;
    const options = { format: S.settings.format, quality: S.settings.quality };
    ADV_KEYS.forEach((k) => (options[k] = !!S.settings[k]));
    let ok = 0, tracks = 0, fail = 0, n = 0;
    const todo = [...sel].sort((a, b) => a - b);
    for (const i of todo) {
      n++; $("#batch-label").textContent = `Ajout ${n}/${todo.length}…`;
      const row = $(`.batch-row[data-i="${i}"]`), kind = row.querySelector(".kind");
      try {
        const r = await api("/api/enqueue-url", { method: "POST", body: { url: urls[i], options: { ...options, whole_playlist: linkKind(urls[i])[1] === "pl" } } });
        ok++; tracks += r.count || 1; row.classList.add("done"); kind.textContent = r.count > 1 ? `${r.count} titres` : "Ajouté";
      } catch (err) { fail++; row.classList.add("fail"); kind.textContent = "Erreur"; kind.title = err.message; }
    }
    $("#batch-label").textContent = fail ? `${ok} ajoutés · ${fail} en erreur` : `✓ ${tracks} titre${tracks > 1 ? "s" : ""} ajouté${tracks > 1 ? "s" : ""}`;
    toast(`${tracks} titre${tracks > 1 ? "s" : ""} ajouté${tracks > 1 ? "s" : ""} à la file`, fail ? `${fail} lien(s) en erreur (survole « Erreur » pour le détail)` : fmtLabel(), fail ? "bad" : "ok");
  };
  sync();
}
function importText(text, source) {
  const urls = extractUrls(text);
  if (!urls.length) return toast("Aucun lien trouvé", source ? `dans ${source}` : "", "bad"), false;
  if (urls.length === 1) { omni.value = urls[0]; omni.dispatchEvent(new Event("input")); loadInfo(urls[0]); return true; }
  renderBatch(urls, source); return true;
}
function importFile(file) {
  if (!file) return;
  if (file.size > 5e6) return toast("Fichier trop gros", "5 Mo maximum", "bad");
  const r = new FileReader();
  r.onload = () => importText(r.result, file.name);
  r.readAsText(file);
}
$("#import-btn").onclick = () => $("#import-file").click();
$("#import-file").addEventListener("change", (e) => { importFile(e.target.files[0]); e.target.value = ""; });
omni.addEventListener("paste", (e) => {   // a text input would glue several pasted lines together
  const t = e.clipboardData?.getData("text") || "";
  if (extractUrls(t).length > 1) { e.preventDefault(); importText(t, "presse-papier"); }
});

/* ───────────── Import of audio files (dialog or drop) ───────────── */
const AUDIO_RE = /\.(mp3|m4a|flac|opus|ogg|wav|aac)$/i;
async function afterImport(paths, skipped = []) {
  S.libDirty = true;
  if (paths.length) {
    toast(paths.length > 1 ? `${paths.length} morceaux importés` : "Morceau importé", `Rangé${paths.length > 1 ? "s" : ""} dans le dossier « Importés » de ta bibliothèque`, "ok");
    paths.forEach((p) => ST.sel.add(p));
    ST.focus = paths[paths.length - 1];
  }
  if (skipped.length) toast(`${skipped.length} fichier${skipped.length > 1 ? "s" : ""} ignoré${skipped.length > 1 ? "s" : ""}`, "Formats acceptés : MP3, M4A, FLAC, OPUS, OGG, WAV, AAC", "bad");
  if (S.view === "library") loadLibrary();
  else if (paths.length && S.view !== "studio") go("studio");
  else if (S.view === "studio") loadStudio();
}
async function importViaDialog() {
  try {
    const r = await api("/api/studio/import", { method: "POST" });
    if (r.imported.length || r.skipped.length) afterImport(r.imported, r.skipped);
  } catch (err) { toast("Import impossible", err.message, "bad"); }
}
async function uploadFiles(files) {
  const done = [], failed = [];
  for (const [i, f] of files.entries()) {
    if (files.length > 1) toast(`Import ${i + 1}/${files.length}`, f.name);
    try {
      const r = await fetch(`/api/studio/upload?name=${encodeURIComponent(f.name)}`, { method: "PUT", headers: { "Content-Type": "application/octet-stream" }, body: f });
      const d = await r.json().catch(() => ({}));
      if (r.status === 404 && !d.error) throw new Error("quitte complètement Moonjor puis relance-le pour activer l'import");
      if (!r.ok) throw new Error(d.error || `Erreur ${r.status}`);
      done.push(...d.imported);
    } catch (err) { failed.push(`${f.name} : ${err.message}`); }
  }
  if (failed.length) toast("Import incomplet", failed[0], "bad");
  afterImport(done);
}
$("#lib-import").onclick = importViaDialog;
$("#st-import").onclick = importViaDialog;

/* ───────────── Studio (remaster) ───────────── */
const ST = { info: null, preset: "mastering", intensity: "normal", output: "flac", sel: new Set(), focus: null, pv: null, pvKey: "", busy: false };
const fmtLufs = (v) => v == null ? "—" : `${v.toFixed(1).replace(".", ",").replace("-", "−")} LUFS`;
const fmtDb = (v) => v == null ? "—" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(1).replace(".", ",")} dB`;
const stTracks = () => S.lib.filter((t) => !t.video && AUDIO_RE.test(t.path));

async function loadStudio() {
  if (!ST.info) {
    try { ST.info = await api("/api/studio"); } catch (err) { $("#st-rows").innerHTML = errorHTML("Studio indisponible", err.message); return; }
    $("#st-output").innerHTML = Object.entries(ST.info.outputs).map(([k, l]) => `<option value="${k}">${esc(l)}</option>`).join("");
    $("#st-output").value = ST.output;
    renderPresets();
  }
  if (S.libDirty || !S.lib.length) {
    try { S.lib = await api("/api/library"); S.libDirty = false; } catch (err) { $("#st-rows").innerHTML = errorHTML("Bibliothèque illisible", err.message); return; }
  }
  const known = new Set(stTracks().map((t) => t.path));
  [...ST.sel].forEach((p) => { if (!known.has(p)) ST.sel.delete(p); });
  if (ST.focus && !known.has(ST.focus)) ST.focus = null;
  renderStudio();
}
function renderPresets() {
  $("#st-presets").innerHTML = ST.info.presets.map((p) => `<button class="preset ${p.id === ST.preset ? "on" : ""}" data-p="${p.id}" role="radio" aria-checked="${p.id === ST.preset}"><i></i><b>${esc(p.name)}</b><small>${esc(p.desc)}</small></button>`).join("");
}
function stVisible() {
  const q = $("#st-filter").value.toLowerCase();
  return stTracks().filter((t) => `${t.title} ${t.artist} ${t.folder}`.toLowerCase().includes(q));
}
function renderStudio() {
  const rows = $("#st-rows"), items = stVisible();
  if (!stTracks().length) {
    rows.innerHTML = `<div class="st-empty"><h4>Aucun morceau pour l'instant</h4><p>Importe des fichiers de ton ordinateur, ou glisse-les sur la fenêtre.</p><button class="btn primary" data-st="import">${ico("upload")} Importer des fichiers</button></div>`;
  } else if (!items.length) {
    rows.innerHTML = `<div class="st-empty"><p>Aucun morceau ne correspond à ce filtre.</p></div>`;
  } else {
    rows.innerHTML = items.map((t) => `<div class="st-row ${ST.sel.has(t.path) ? "on" : ""} ${ST.focus === t.path ? "focus" : ""}" data-path="${esc(t.path)}">
      <span class="check ${ST.sel.has(t.path) ? "on" : ""}">${ico("check")}</span>
      <span class="cov" style="background:${genArt(t.title)}">${ico("music")}<img src="/api/cover?path=${encodeURIComponent(t.path)}&v=${S.coverBust || 0}" alt="" loading="lazy" onerror="this.remove()"></span>
      <span style="min-width:0"><b>${esc(t.title)}</b><small>${t.remaster ? `<span class="rm-tag">Remaster</span> · ` : ""}${esc(t.artist || t.folder || "—")}</small></span>
      <span class="ext">${esc(t.ext)}</span></div>`).join("");
  }
  stSync();
}
function stSync() {
  const n = ST.sel.size;
  $("#st-count").textContent = n ? `${n} morceau${n > 1 ? "x" : ""} choisi${n > 1 ? "s" : ""}` : "Aucun morceau choisi";
  const vis = stVisible();
  $("#st-all").classList.toggle("on", vis.length > 0 && vis.every((t) => ST.sel.has(t.path)));
  $("#st-go").disabled = !n || ST.busy;
  $("#st-go-label").textContent = n > 1 ? `Remasteriser ${n} morceaux` : "Remasteriser";
  renderAB();
}
$("#st-rows").addEventListener("click", (e) => {
  if (e.target.closest('[data-st="import"]')) return importViaDialog();
  const row = e.target.closest(".st-row"); if (!row) return;
  const p = row.dataset.path;
  if (ST.sel.has(p) && ST.focus === p) ST.sel.delete(p);
  else ST.sel.add(p);
  ST.focus = ST.sel.has(p) ? p : [...ST.sel].pop() || null;
  renderStudio();
});
$("#st-all").onclick = () => {
  const vis = stVisible(), all = vis.every((t) => ST.sel.has(t.path));
  vis.forEach((t) => (all ? ST.sel.delete(t.path) : ST.sel.add(t.path)));
  if (!ST.sel.has(ST.focus)) ST.focus = [...ST.sel][0] || null;
  renderStudio();
};
$("#st-filter").addEventListener("input", renderStudio);
$("#st-presets").addEventListener("click", (e) => {
  const b = e.target.closest("[data-p]"); if (!b) return;
  ST.preset = b.dataset.p; renderPresets(); renderAB();
});
$("#st-intensity").addEventListener("click", (e) => {
  const b = e.target.closest("[data-v]"); if (!b) return;
  ST.intensity = b.dataset.v;
  $$("#st-intensity button").forEach((x) => x.classList.toggle("on", x === b));
  renderAB();
});
$("#st-output").addEventListener("change", (e) => { ST.output = e.target.value; });

/* A/B: both clips play in sync; switching only swaps which one is heard. */
const abA = new Audio(), abB = new Audio();
let abSide = "b", abRaf = 0;
function abStop() {
  abA.pause(); abB.pause(); cancelAnimationFrame(abRaf);
  const b = $("#ab-play"); if (b) b.innerHTML = ico("play");
}
function abApply() { abA.muted = abSide !== "a"; abB.muted = abSide !== "b"; }
function abTick() {
  const bar = $("#ab-bar i");
  if (bar && abA.duration) bar.style.width = (abA.currentTime / abA.duration * 100) + "%";
  if (Math.abs(abA.currentTime - abB.currentTime) > 0.08) abB.currentTime = abA.currentTime;
  if (!abA.paused) abRaf = requestAnimationFrame(abTick);
}
abA.addEventListener("ended", abStop);
function renderAB() {
  const box = $("#st-ab"), t = stTracks().find((x) => x.path === ST.focus);
  const key = `${ST.focus}|${ST.preset}|${ST.intensity}`;
  if (!t) { abStop(); box.innerHTML = `<div class="ab-head"><b>Écouter avant / après</b></div><small class="hint">Choisis un morceau pour comparer l'original et le remaster sur un passage de 20 secondes.</small>`; return; }
  const ready = ST.pv && ST.pvKey === key;
  if (!ready) abStop();
  const name = ST.info?.presets.find((p) => p.id === ST.preset)?.name || "";
  box.innerHTML = `<div class="ab-head"><div style="min-width:0"><b>${esc(t.title)}</b><small>${esc(name)} · intensité ${({ leger: "légère", normal: "normale", fort: "forte" })[ST.intensity]}</small></div></div>
    <div class="ab-body">${ready ? `
      <div class="ab-ctl"><button class="play-btn" id="ab-play" title="Lecture / pause">${ico(abA.paused ? "play" : "pause")}</button>
        <div class="ab-switch ${abSide}" id="ab-switch"><button data-ab="a" class="${abSide === "a" ? "on" : ""}">Original</button><button data-ab="b" class="${abSide === "b" ? "on" : ""}">Remaster</button></div></div>
      <div class="ab-bar" id="ab-bar"><i></i></div>
      <div class="ab-stats"><div>Original<b>${fmtLufs(ST.pv.before.I)}</b>crête ${fmtDb(ST.pv.before.TP)}</div><div>Remaster<b>${fmtLufs(ST.pv.after.I)}</b>crête ${fmtDb(ST.pv.after.TP)}</div></div>`
    : `<button class="btn ghost" id="ab-make" ${ST.busy ? "disabled" : ""}>${ST.busy ? `<i class="spin"></i> Préparation de l'aperçu…` : `${ico("wave")} Préparer l'aperçu`}</button>`}</div>
    <small class="hint">${ready ? "Les deux versions sont jouées au même volume : tu entends seulement la différence de son. Touche A ou B pour basculer." : "20 secondes du morceau, traitées avec ces réglages."}</small>`;
}
$("#st-ab").addEventListener("click", async (e) => {
  if (e.target.closest("#ab-make")) {
    const key = `${ST.focus}|${ST.preset}|${ST.intensity}`;
    ST.busy = true; renderAB();
    try {
      ST.pv = await api("/api/studio/preview", { method: "POST", body: { path: ST.focus, preset: ST.preset, intensity: ST.intensity } });
      ST.pvKey = key;
      abA.src = `/api/studio/preview/${ST.pv.id}/a`; abB.src = `/api/studio/preview/${ST.pv.id}/b`;
      abSide = "b"; abApply();
    } catch (err) { toast("Aperçu impossible", err.message, "bad"); }
    ST.busy = false; stSync();
    return;
  }
  if (e.target.closest("#ab-play")) {
    if (abA.paused) {
      pause(); abApply();
      abB.currentTime = abA.currentTime;
      await Promise.all([abA.play(), abB.play()]).catch(() => {});
      $("#ab-play").innerHTML = ico("pause"); abTick();
    } else abStop();
    return;
  }
  const side = e.target.closest("[data-ab]");
  if (side) { abSide = side.dataset.ab; abApply(); $("#ab-switch").className = `ab-switch ${abSide}`; $$("#ab-switch button").forEach((b) => b.classList.toggle("on", b.dataset.ab === abSide)); return; }
  const bar = e.target.closest("#ab-bar");
  if (bar && abA.duration) { const r = bar.getBoundingClientRect(); abA.currentTime = abB.currentTime = (e.clientX - r.left) / r.width * abA.duration; abTick(); }
});
document.addEventListener("keydown", (e) => {
  if (S.view !== "studio" || typing(e) || !ST.pv || !$("#ab-switch")) return;
  const k = e.key.toLowerCase();
  if (k === "a" || k === "b") { e.preventDefault(); $(`#ab-switch [data-ab="${k}"]`).click(); }
});
$("#st-go").onclick = async () => {
  const paths = [...ST.sel];
  if (!paths.length) return;
  $("#st-go").disabled = true;
  try {
    const r = await api("/api/studio/remaster", { method: "POST", body: { paths, preset: ST.preset, intensity: ST.intensity, output: ST.output } });
    toast(r.jobs.length > 1 ? `${r.jobs.length} remasters lancés` : "Remaster lancé", "Suis l'avancement dans Téléchargements", "ok");
  } catch (err) { toast("Remaster impossible", err.message, "bad"); }
  stSync();
};

/* ───────────── History ───────────── */
async function loadHistory() {
  const box = $("#history-list");
  let h = [];
  try { h = await api("/api/history"); } catch (err) { box.innerHTML = errorHTML("Historique illisible", err.message); return; }
  if (!h.length) { box.innerHTML = `<div class="empty"><div class="big">${ico("clock")}</div><h4>Aucun historique</h4><p>Tes téléchargements terminés s'afficheront ici.</p></div>`; return; }
  box.innerHTML = h.map((x, i) => `
    <div class="job done" data-i="${i}" style="animation-delay:${Math.min(i, 20) * 20}ms">
      <div class="jt" style="background-image:url('${esc(x.thumbnail)}')"><span class="fmt">${esc(x.format || "")}</span></div>
      <div class="info"><b>${esc(x.title)}</b><small>${esc(x.channel || "")}</small>
        <div class="line" style="margin-top:6px"><span>${ico("clock")} ${fmtAgo(x.date)}</span>${x.duration ? `<span>${fmtDur(x.duration)}</span>` : ""}</div></div>
      <div class="jb">
        <a class="icon-btn" href="${esc(x.url)}" target="_blank" rel="noopener" title="Ouvrir sur YouTube">${ico("external")}</a>
        <button class="icon-btn" data-h="again" title="Télécharger à nouveau (${fmtLabel()})">${ico("retry")}</button>
        ${x.filepath && x.exists !== false ? `<button class="icon-btn" data-h="play" title="Lire">${ico("play")}</button>` : `<span class="icon-btn" title="Fichier supprimé ou déplacé" style="opacity:.35">${ico("x")}</span>`}
      </div>
    </div>`).join("");
  box.onclick = (e) => {
    const b = e.target.closest("[data-h]"); if (!b) return;
    const x = h[+b.closest(".job").dataset.i];
    if (b.dataset.h === "again") enqueue([x]);
    if (b.dataset.h === "play") playFile({ path: x.filepath, title: x.title, artist: x.channel, thumbnail: x.thumbnail, video: /\.(mp4|webm|mkv)$/i.test(x.filepath) });
  };
}
$("#clear-history").onclick = async () => {
  if (await confirmBox("Effacer l'historique ?", "Tes fichiers ne seront pas supprimés, seulement la liste.", "Effacer")) {
    await api("/api/history", { method: "DELETE" }); loadHistory(); toast("Historique effacé", "", "ok");
  }
};

/* ───────────── Settings ───────────── */
let saveTimer;
async function saveSettings(patch, silent = true) {
  const before = { ...S.settings };
  Object.assign(S.settings, patch);
  try { S.settings = await api("/api/settings", { method: "POST", body: patch }); if (!silent) toast("Réglages enregistrés", "", "ok"); return true; }
  catch (err) { S.settings = before; toast("Réglage refusé", err.message, "bad"); fillSettings(); return false; }
}
function fillSettings() {
  const s = S.settings;
  $$("[data-set]").forEach((el) => {
    const k = el.dataset.set;
    if (el.type === "checkbox") el.checked = !!s[k]; else el.value = s[k] ?? "";
  });
  $$("[data-opt]").forEach((el) => (el.checked = !!s[el.dataset.opt]));
  $("#conc-val").textContent = s.concurrency;
  $("#tpl-presets").innerHTML = TEMPLATES.map(([l, t]) => `<button class="chip ${t === s.filename_template ? "on" : ""}" data-tpl="${esc(t)}">${esc(l)}</button>`).join("");
  $("#accents").innerHTML = Object.entries(ACCENTS).map(([k, [a, b]]) => `<button class="accent ${k === s.accent ? "on" : ""}" data-acc="${k}" title="${b}" aria-label="${b}" style="background:${a}"></button>`).join("");
  document.documentElement.dataset.accent = s.accent || "violet";
}
$$("[data-set]").forEach((el) => {
  const k = el.dataset.set;
  const handler = () => {
    const v = el.type === "checkbox" ? el.checked : el.type === "range" ? +el.value : el.value;
    if (k === "concurrency") $("#conc-val").textContent = v;
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => { saveSettings({ [k]: v }); if (k === "output_dir") S.libDirty = true; if (k === "filename_template") fillSettings(); }, el.type === "checkbox" || el.tagName === "SELECT" ? 0 : 500);
  };
  el.addEventListener(el.type === "checkbox" || el.tagName === "SELECT" ? "change" : "input", handler);
});
$("#tpl-presets").addEventListener("click", (e) => {
  const c = e.target.closest("[data-tpl]"); if (!c) return;
  $("#set-filename_template").value = c.dataset.tpl;
  saveSettings({ filename_template: c.dataset.tpl }).then(fillSettings);
});
$("#accents").addEventListener("click", (e) => {
  const c = e.target.closest("[data-acc]"); if (!c) return;
  document.documentElement.dataset.accent = c.dataset.acc;
  saveSettings({ accent: c.dataset.acc }).then(fillSettings);
  vizColors = null;
});
$("#pick-folder").onclick = async () => {
  try {
    const r = await api("/api/pick-folder", { method: "POST" });
    if (r.path) { $("#set-output_dir").value = r.path; await saveSettings({ output_dir: r.path }); S.libDirty = true; toast("Dossier mis à jour", r.path, "ok"); }
  } catch (err) { toast("Sélecteur indisponible", "Saisis le chemin à la main.", "bad"); }
};

/* ───────────── Player ───────────── */
const audio = $("#audio");
const P = { list: [], idx: -1, shuffle: false, repeat: "off" };
let actx, analyser, vizColors;

function setCover(el, t) {
  const url = t.video ? t.thumbnail : `/api/cover?path=${encodeURIComponent(t.path)}&v=${S.coverBust || 0}`;
  el.style.backgroundImage = `url('${url}')${t.thumbnail ? `, url('${t.thumbnail}')` : ""}, ${genArt(t.title)}`;
}
function playFile(t, list = null, idx = 0) {
  if (t.video) {
    pause();
    openModal(`<div class="frame"><video src="/api/file?path=${encodeURIComponent(t.path)}" controls autoplay></video></div><div class="mfoot"><div><b>${esc(t.title)}</b><small>${esc(t.artist || "")}</small></div><button class="btn ghost" onclick="closeModal()">${ico("x")} Fermer</button></div>`);
    return;
  }
  P.list = list || [t]; P.idx = list ? idx : 0;
  loadTrack(P.list[P.idx]);
}
function loadTrack(t) {
  S.current = t;
  audio.src = `/api/file?path=${encodeURIComponent(t.path)}`;
  $("#p-title").textContent = t.title;
  $("#p-artist").textContent = t.artist || t.folder || "";
  setCover($("#p-cover"), t);
  play();
  if ("mediaSession" in navigator) {
    navigator.mediaSession.metadata = new MediaMetadata({ title: t.title, artist: t.artist || "", album: "Moonjor", artwork: t.thumbnail ? [{ src: t.thumbnail }] : [] });
  }
  if (S.view === "library") renderLibrary();
  if (LY.open) loadLyrics();
}
function initAudioGraph() {
  if (actx) return;
  try {
    actx = new (window.AudioContext || window.webkitAudioContext)();
    const src = actx.createMediaElementSource(audio);
    analyser = actx.createAnalyser(); analyser.fftSize = 256; analyser.smoothingTimeConstant = .8;
    src.connect(analyser); analyser.connect(actx.destination);
    drawViz();
  } catch { /* visualizer optional */ }
}
function play() { if (!audio.src) return; initAudioGraph(); actx?.resume(); audio.play().catch(() => {}); }
function pause() { audio.pause(); }
function togglePlay() {
  if (!audio.src) { const l = (S.lib.length ? libItems() : []).filter((x) => !x.video); if (l.length) playFile(l[0], l, 0); else toast("Rien à lire", "Télécharge ou importe d'abord un titre"); return; }
  audio.paused ? play() : pause();
}
function next(auto = false) {
  if (!P.list.length) return;
  if (auto && P.repeat === "one") { audio.currentTime = 0; return play(); }
  let i = P.shuffle ? Math.floor(Math.random() * P.list.length) : P.idx + 1;
  if (i >= P.list.length) { if (P.repeat === "all" || !auto) i = 0; else return; }
  P.idx = i; loadTrack(P.list[i]);
}
function prev() {
  if (audio.currentTime > 3 || !P.list.length) { audio.currentTime = 0; return; }
  P.idx = (P.idx - 1 + P.list.length) % P.list.length; loadTrack(P.list[P.idx]);
}
const syncPlayBtn = () => {
  $("#p-play").innerHTML = ico(audio.paused ? "play" : "pause");
  $$(".lt.playing").forEach((el) => { el.classList.toggle("paused", audio.paused); el.querySelector(".play-fab").innerHTML = ico(audio.paused ? "play" : "pause"); });
};
audio.addEventListener("play", syncPlayBtn);
audio.addEventListener("play", abStop);   // the Studio's A/B stops when the main player starts
audio.addEventListener("pause", syncPlayBtn);
audio.addEventListener("ended", () => next(true));
audio.addEventListener("error", () => { if (audio.src) toast("Lecture impossible", S.current?.title || "", "bad"); });
audio.addEventListener("timeupdate", () => {
  const d = audio.duration || 0;
  $("#p-cur").textContent = fmtDur(audio.currentTime);
  $("#p-dur").textContent = fmtDur(d);
  if (!seeking) $("#p-fill").style.width = d ? (audio.currentTime / d * 100) + "%" : "0";
  if (LY.open && LY.lines.length) syncLyrics();
});
audio.addEventListener("progress", () => {
  const d = audio.duration; if (!d || !audio.buffered.length) return;
  $("#p-buf").style.width = (audio.buffered.end(audio.buffered.length - 1) / d * 100) + "%";
});
$("#p-play").onclick = togglePlay;
$("#p-next").onclick = () => next();
$("#p-prev").onclick = prev;
$("#p-shuffle").onclick = (e) => { P.shuffle = !P.shuffle; e.currentTarget.classList.toggle("on", P.shuffle); toast(P.shuffle ? "Lecture aléatoire activée" : "Lecture aléatoire désactivée"); };
$("#p-repeat").onclick = (e) => {
  P.repeat = { off: "all", all: "one", one: "off" }[P.repeat];
  e.currentTarget.classList.toggle("on", P.repeat !== "off");
  e.currentTarget.innerHTML = ico(P.repeat === "one" ? "repeat-1" : "repeat");
};
if ("mediaSession" in navigator) {
  navigator.mediaSession.setActionHandler("play", play);
  navigator.mediaSession.setActionHandler("pause", pause);
  navigator.mediaSession.setActionHandler("nexttrack", () => next());
  navigator.mediaSession.setActionHandler("previoustrack", prev);
}

/* draggable ranges */
let seeking = false;
function dragRange(el, onMove, onEnd) {
  const pos = (e) => { const r = el.getBoundingClientRect(); return Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)); };
  el.addEventListener("pointerdown", (e) => {
    el.setPointerCapture(e.pointerId); onMove(pos(e), true);
    const mv = (ev) => onMove(pos(ev), true);
    const up = (ev) => { el.removeEventListener("pointermove", mv); el.removeEventListener("pointerup", up); onEnd?.(pos(ev)); };
    el.addEventListener("pointermove", mv); el.addEventListener("pointerup", up);
  });
}
dragRange($("#p-bar"), (f) => { seeking = true; $("#p-fill").style.width = f * 100 + "%"; $("#p-cur").textContent = fmtDur(f * (audio.duration || 0)); },
  (f) => { seeking = false; if (audio.duration) audio.currentTime = f * audio.duration; });
const setVol = (v) => {
  audio.volume = v; audio.muted = v === 0;
  $("#p-vol-fill").style.width = v * 100 + "%";
  $("#p-mute").innerHTML = ico(v === 0 ? "volume-x" : "volume");
  try { localStorage.setItem("mj.vol", v); } catch {}
};
dragRange($("#p-vol"), setVol);
let lastVol = 0.8;
$("#p-mute").onclick = () => { if (audio.volume > 0) { lastVol = audio.volume; setVol(0); } else setVol(lastVol || .8); };
try { setVol(parseFloat(localStorage.getItem("mj.vol") ?? "0.8")); } catch { setVol(.8); }

/* Visualizer */
function drawViz() {
  const cv = $("#viz"), ctx = cv.getContext("2d"), data = new Uint8Array(analyser.frequencyBinCount);
  const loop = () => {
    requestAnimationFrame(loop);
    const w = cv.clientWidth, h = cv.clientHeight, dpr = devicePixelRatio || 1;
    if (cv.width !== w * dpr) { cv.width = w * dpr; cv.height = h * dpr; }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    if (audio.paused) return;
    analyser.getByteFrequencyData(data);
    if (!vizColors) { const cs = getComputedStyle(document.documentElement); vizColors = [cs.getPropertyValue("--a1").trim(), cs.getPropertyValue("--a2").trim()]; }
    const g = ctx.createLinearGradient(0, 0, w, 0); g.addColorStop(0, vizColors[0]); g.addColorStop(1, vizColors[1]);
    ctx.fillStyle = g;
    const bars = 96, bw = w / bars;
    for (let i = 0; i < bars; i++) {
      const k = Math.abs(i - bars / 2) / (bars / 2);                // mirror from the centre
      const v = data[Math.floor(k * data.length * .7)] / 255;
      const bh = Math.max(2, v * v * h * .9);
      ctx.globalAlpha = .25 + v * .5;
      ctx.fillRect(i * bw + 1, h - bh, bw - 2, bh);
    }
    ctx.globalAlpha = 1;
  };
  loop();
}

/* ───────────── Global shortcuts, paste & drop ───────────── */
const typing = (e) => /INPUT|TEXTAREA|SELECT/.test(e.target.tagName) || e.target.isContentEditable;
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !$("#modal").hidden) return closeModal();
  if (!$("#modal").hidden) return;
  if ((e.key === "/" && !typing(e)) || (e.key.toLowerCase() === "k" && (e.ctrlKey || e.metaKey))) {
    e.preventDefault(); go("home"); omni.focus(); omni.select(); return;
  }
  if (typing(e) || e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.code === "Space") { e.preventDefault(); togglePlay(); }
  if (e.key === "ArrowRight" && audio.src) audio.currentTime += 10;
  if (e.key === "ArrowLeft" && audio.src) audio.currentTime -= 10;
  const views = ["home", "queue", "library", "studio", "history", "settings"];
  if (/^[1-6]$/.test(e.key)) go(views[+e.key - 1]);
  if (e.key.toLowerCase() === "l") toggleLyrics();
});
document.addEventListener("paste", (e) => {
  if (typing(e)) return;
  const t = (e.clipboardData?.getData("text") || "").trim();
  if (extractUrls(t).length > 1) importText(t, "presse-papier");
  else if (t && isUrl(t)) { omni.value = t; omni.dispatchEvent(new Event("input")); loadInfo(t); }
});
let dragDepth = 0;
window.addEventListener("dragenter", (e) => { e.preventDefault(); dragDepth++; $("#dropzone").classList.add("on"); });
window.addEventListener("dragleave", () => { if (--dragDepth <= 0) { dragDepth = 0; $("#dropzone").classList.remove("on"); } });
window.addEventListener("dragover", (e) => e.preventDefault());
window.addEventListener("drop", (e) => {
  e.preventDefault(); dragDepth = 0; $("#dropzone").classList.remove("on");
  const files = [...(e.dataTransfer.files || [])];
  const audioFiles = files.filter((f) => AUDIO_RE.test(f.name));
  if (audioFiles.length) return uploadFiles(audioFiles);
  const file = files[0];
  if (file) return /\.(txt|csv|m3u8?)$/i.test(file.name) || file.type.startsWith("text/") ? importFile(file)
    : toast("Fichier non pris en charge", "Dépose des fichiers audio, un lien, ou un fichier .txt / .csv de liens", "bad");
  const t = e.dataTransfer.getData("text/uri-list") || e.dataTransfer.getData("text/plain") || "";
  if (!importText(t, "glisser-déposer")) toast("Lien non reconnu", "Dépose un lien YouTube", "bad");
});

/* ───────────── Lyrics panel ───────────── */
const LY = { open: false, lines: [], idx: -1, path: null };
function toggleLyrics(force) {
  LY.open = force ?? !LY.open;
  $("#lyrics-panel").hidden = !LY.open;
  $("#p-lyrics").classList.toggle("on", LY.open);
  if (LY.open) loadLyrics();
}
async function loadLyrics(fetchOnline = false) {
  const body = $("#ly-body"), t = S.current;
  $("#ly-title").textContent = t ? t.title : "Paroles";
  $("#ly-sub").textContent = t ? (t.artist || "") : "";
  LY.lines = []; LY.idx = -1; LY.path = t?.path || null;
  body.className = "ly-body";
  if (!t) { body.innerHTML = `<div class="ly-empty">Lance un titre pour voir ses paroles.</div>`; return; }
  body.innerHTML = `<div class="ly-empty"><i class="spin" style="display:inline-block"></i></div>`;
  let d;
  try {
    d = fetchOnline ? await api("/api/lyrics", { method: "POST", body: { path: t.path } }) : await api(`/api/lyrics?path=${encodeURIComponent(t.path)}`);
  } catch (err) {
    if (LY.path !== t.path) return;
    body.innerHTML = `<div class="ly-empty">${esc(fetchOnline ? err.message : "Paroles indisponibles.")}</div>`;
    return;
  }
  if (LY.path !== t.path) return;
  if (d.lines?.length) {
    LY.lines = d.lines;
    body.innerHTML = d.lines.map(([time, text], i) => `<button class="ly-line ${text ? "" : "gap"}" data-t="${time}" data-i="${i}">${esc(text) || "♪"}</button>`).join("");
    syncLyrics(true);
  } else if (d.plain) {
    body.className = "ly-body plain";
    body.textContent = d.plain;
  } else {
    body.innerHTML = `<div class="ly-empty">Pas de paroles enregistrées pour ce titre.<br><button class="btn ghost" id="ly-fetch">${ico("search")} Chercher les paroles</button></div>`;
  }
}
function syncLyrics(force = false) {
  const t = audio.currentTime + 0.25;
  let i = LY.lines.findIndex(([time]) => time > t) - 1;
  if (i === -2) i = LY.lines.length - 1;
  if (i === LY.idx && !force) return;
  LY.idx = i;
  $$(".ly-line").forEach((el, k) => { el.classList.toggle("now", k === i); el.classList.toggle("past", k < i); });
  const cur = $(`.ly-line[data-i="${Math.max(i, 0)}"]`), body = $("#ly-body");
  if (cur) body.scrollTo({ top: cur.offsetTop - body.clientHeight * 0.35, behavior: force ? "auto" : "smooth" });
}
$("#p-lyrics").onclick = () => toggleLyrics();
$("#ly-close").onclick = () => toggleLyrics(false);
$("#ly-body").addEventListener("click", (e) => {
  const line = e.target.closest(".ly-line");
  if (line && audio.src) { audio.currentTime = +line.dataset.t; play(); }
  if (e.target.closest("#ly-fetch")) loadLyrics(true);
});

/* ───────────── yt-dlp updates & restart ───────────── */
let updTimer;
async function loadUpdate(action) {
  let st;
  try {
    st = action ? await api(`/api/update/${action}`, { method: "POST" }) : await api("/api/update");
  } catch (err) { return; }
  renderUpdate(st);
  clearTimeout(updTimer);
  if (st.installing) updTimer = setTimeout(() => loadUpdate(), 1500);
}
function renderUpdate(st) {
  const pill = $("#ub-pill"), acts = $("#ub-actions");
  $("#ub-version").textContent = `Version ${st.current}${st.latest ? ` · dernière : ${st.latest}` : ""}`;
  let cls = "", label = "", buttons = "";
  if (st.installing) { cls = "new"; label = "Installation…"; }
  else if (st.restart_required) { cls = "new"; label = `${st.installed} prête`; buttons = `<button class="btn primary" data-u="restart">${ico("power")} Redémarrer Moonjor</button>`; }
  else if (st.update_available) { cls = "new"; label = "Mise à jour dispo"; buttons = `<button class="btn primary" data-u="install">${ico("download")} Mettre à jour</button>`; }
  else if (st.error) { cls = "warn"; label = "Hors ligne"; buttons = `<button class="btn ghost" data-u="check">${ico("retry")} Réessayer</button>`; }
  else if (st.latest) { cls = "ok"; label = "À jour"; buttons = `<button class="btn ghost" data-u="check">${ico("retry")} Vérifier</button>`; }
  else { label = "…"; }
  pill.className = `pill-status ${cls}`;
  pill.textContent = label;
  acts.innerHTML = buttons + (st.error ? `<small style="color:var(--warn);flex-basis:100%">${esc(st.error)}</small>` : "");
  const chip = $("#update-chip");
  chip.hidden = !(st.update_available || st.restart_required);
  chip.querySelector("span").textContent = st.restart_required ? "Redémarrer pour la mise à jour" : "Mise à jour dispo";
}
$("#ub-actions").addEventListener("click", (e) => {
  const b = e.target.closest("[data-u]"); if (!b) return;
  if (b.dataset.u === "restart") return restartApp();
  b.disabled = true;
  loadUpdate(b.dataset.u);
  if (b.dataset.u === "install") setTimeout(() => loadUpdate(), 400);
});
$("#update-chip").onclick = () => go("settings");
async function restartApp() {
  document.body.insertAdjacentHTML("beforeend", `<div class="restart-veil"><div><i class="spin"></i>Redémarrage de Moonjor…</div></div>`);
  try { await api("/api/restart", { method: "POST" }); } catch {}
  await new Promise((r) => setTimeout(r, 1500));
  for (let i = 0; i < 60; i++) {
    try { await api("/api/status"); location.reload(); return; } catch { await new Promise((r) => setTimeout(r, 500)); }
  }
}

/* ───────────── Moonjor self-update (GitHub Releases) ───────────── */
const AU = { st: null, notes: false, timer: null };
const mdLite = (md) => esc(md).split(/\r?\n/).reduce((html, line) => {
  const l = line.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/`(.+?)`/g, "<code>$1</code>");
  if (/^\s*[-*] /.test(line)) return html + `<li>${l.replace(/^\s*[-*] /, "")}</li>`;
  if (/^#+ /.test(line)) return html + `<p><strong>${l.replace(/^#+ /, "")}</strong></p>`;
  return html + (l.trim() ? `<p>${l}</p>` : "");
}, "").replace(/(<li>.*?<\/li>)+/gs, (m) => `<ul>${m}</ul>`);
const auDismissed = (v) => { try { return localStorage.getItem("mj.au.later") === v; } catch { return false; } };

async function loadAppUpdate(action) {
  let st;
  try {
    st = action ? await api(`/api/app-update/${action}`, { method: "POST" }) : await api("/api/app-update");
  } catch (err) { if (action) toast("Mise à jour", err.message, "bad"); return; }
  AU.st = st;
  renderAppUpdate();
  clearTimeout(AU.timer);
  if (st.downloading) AU.timer = setTimeout(() => loadAppUpdate(), 700);
}
function renderAppUpdate() {
  const st = AU.st; if (!st) return;
  $("#au-version").textContent = `Version ${st.current}${st.latest ? ` · dernière publiée : ${st.latest}` : ""}`;
  const pill = $("#au-pill");
  pill.className = `pill-status ${st.update_available ? "new" : st.error ? "warn" : st.checked ? "ok" : ""}`;
  pill.textContent = st.update_available ? `${st.latest} disponible` : st.error ? "Hors ligne" : st.checked ? (st.latest ? "À jour" : "Aucune version publiée") : "…";
  $("#au-actions").innerHTML = st.update_available
    ? `<button class="btn primary" data-au="show">${ico("download")} Voir la mise à jour</button>`
    : `<button class="btn ghost" data-au="check">${ico("retry")} Vérifier</button>${st.error ? `<small style="color:var(--warn);flex-basis:100%">${esc(st.error)}</small>` : ""}`;

  const box = $("#app-update");
  const show = st.update_available && (st.downloading || st.ready || st.installing || !auDismissed(st.latest) || AU.force);
  box.hidden = !show;
  if (!show) return;
  let title = `Moonjor ${esc(st.latest)} est disponible`, sub = "Tes réglages, ton historique et ta musique sont conservés.", btns = "", extra = "";
  if (st.installing) { title = "Installation de la mise à jour…"; sub = "Moonjor va se fermer puis redémarrer tout seul."; }
  else if (st.downloading) { title = `Téléchargement de Moonjor ${esc(st.latest)}…`; sub = `${Math.round(st.progress || 0)} %${st.size ? ` de ${fmtBytes(st.size)}` : ""}`; extra = `<div class="au-bar"><i style="width:${st.progress || 0}%"></i></div>`; }
  else if (st.ready) { title = `Moonjor ${esc(st.latest)} est prêt à être installé`; sub = "Le fichier a été vérifié (empreinte SHA-256). L'installation prend quelques secondes.";
    btns = `<button class="btn primary" data-au="install">${ico("power")} Installer et redémarrer</button>`; }
  else if (st.can_install) btns = `<button class="btn primary" data-au="download">${ico("download")} Mettre à jour</button>`;
  else if (st.url) btns = `<a class="btn primary" href="${esc(st.url)}" target="_blank" rel="noopener">${ico("external")} Télécharger</a>`;
  if (!st.downloading && !st.installing) {
    if (st.notes) btns = `<button class="btn ghost" data-au="notes">${AU.notes ? "Masquer" : "Nouveautés"}</button>` + btns;
    if (!st.ready) btns += `<button class="btn ghost" data-au="later">Plus tard</button>`;
  }
  if (AU.notes && st.notes) extra += `<div class="au-notes">${mdLite(st.notes)}</div>`;
  if (st.error && !st.downloading) sub = `<span style="color:var(--warn)">${esc(st.error)}</span>`;
  box.innerHTML = `<div class="au-ico">${ico("sparkles")}</div><div><b>${title}</b><small>${sub}</small></div><div class="au-btns">${btns}</div>${extra}`;
}
async function installAppUpdate() {
  try { await api("/api/app-update/install", { method: "POST" }); }
  catch (err) { toast("Installation impossible", err.message, "bad"); return; }
  document.body.insertAdjacentHTML("beforeend", `<div class="restart-veil"><div><i class="spin"></i>Installation de Moonjor ${esc(AU.st.latest)}…<br><small style="font:400 14px var(--font);color:var(--muted)">La nouvelle version s'ouvrira toute seule.</small></div></div>`);
  const target = AU.st.latest;
  for (let i = 0; i < 240; i++) {   // the installer relaunches Moonjor: reload when the new version answers
    await new Promise((r) => setTimeout(r, 1000));
    try { const s = await api("/api/status"); if (s.version === target) { location.reload(); return; } } catch {}
  }
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-au]"); if (!b) return;
  const a = b.dataset.au;
  if (a === "check") { b.disabled = true; loadAppUpdate("check").then(() => toast(AU.st?.update_available ? `Moonjor ${AU.st.latest} est disponible` : "Moonjor est à jour", "", AU.st?.update_available ? "" : "ok")); }
  if (a === "show") { AU.force = true; go("home"); renderAppUpdate(); }
  if (a === "notes") { AU.notes = !AU.notes; renderAppUpdate(); }
  if (a === "later") { try { localStorage.setItem("mj.au.later", AU.st.latest); } catch {} AU.force = false; renderAppUpdate(); }
  if (a === "download") loadAppUpdate("download");
  if (a === "install") installAppUpdate();
});

/* ───────────── First launch ───────────── */
function startOnboarding() {
  let step = 0;
  const fmts = [["mp3", "MP3", "Compatible partout"], ["m4a", "M4A", "Idéal iPhone / Mac"], ["flac", "FLAC", "Sans perte"], ["opus", "OPUS", "Le plus léger"]];
  const steps = [
    () => ({ title: "Bienvenue dans Moonjor", sub: "Ta musique YouTube, propre et rangée, en un clic.", body: `<ul>
      <li><span class="fi">${ico("search")}</span><div><b>Cherche ou colle un lien</b><small>Vidéo, playlist, Mix ou YouTube Music. Ctrl+V marche n'importe où.</small></div></li>
      <li><span class="fi">${ico("image")}</span><div><b>Fichiers impeccables</b><small>Pochette carrée, titre, artiste, album et paroles intégrés.</small></div></li>
      <li><span class="fi">${ico("puzzle")}</span><div><b>Directement depuis YouTube</b><small>Avec l'extension Chrome, un bouton « Télécharger » sous chaque vidéo.</small></div></li></ul>` }),
    () => ({ title: "Où ranger ta musique ?", sub: "Tu pourras changer ça plus tard dans Réglages.", body: `
      <div class="field"><label>Dossier de destination</label><div class="row"><input class="input" id="ob-dir" value="${esc(S.settings.output_dir)}"><button class="btn ghost" data-ob="pick">Parcourir…</button></div></div>
      <div class="field"><label>Format préféré</label><div class="ob-fmts">${fmts.map(([id, l, d]) => `<button data-obf="${id}" class="${S.settings.format === id ? "on" : ""}"><b>${l}</b><small>${d}</small></button>`).join("")}</div></div>` }),
    () => ({ title: "Télécharger depuis YouTube", sub: "Optionnel : ajoute le bouton Moonjor sous les vidéos.", body: `<ul>
      <li><span class="fi">${ico("puzzle")}</span><div><b>Extension Chrome (Edge, Brave…)</b><small>Chrome demande 3 clics pour l'ajouter : l'assistant te guide et confirme quand c'est bon.</small></div></li></ul>
      <div class="row" style="margin-top:16px"><button class="btn primary" data-ob="ext">${ico("puzzle")} Ajouter l'extension</button></div>` }),
    () => ({ title: "C'est prêt !", sub: "Quelques astuces pour aller vite :", body: `<ul>
      <li><span class="fi"><kbd>/</kbd></span><div><b>Rechercher</b><small>Appuie sur / ou Ctrl+K depuis n'importe où.</small></div></li>
      <li><span class="fi"><kbd>L</kbd></span><div><b>Paroles en karaoké</b><small>Pendant la lecture, pour suivre les paroles synchronisées.</small></div></li>
      <li><span class="fi">${ico("alert")}</span><div><b>Un souci ?</b><small>Réglages → Aide → Signaler un problème.</small></div></li></ul>` }),
  ];
  const finish = () => { saveSettings({ onboarded: true }); closeModal(); omni.focus(); };
  const render = () => {
    const s = steps[step]();
    const card = openModal(`<div class="ob-hero"><div class="logo"><span></span></div><h4>${s.title}</h4><p>${s.sub}</p></div>
      <div class="ob-body">${s.body}</div>
      <div class="ob-foot"><div class="ob-dots">${steps.map((_, i) => `<i class="${i === step ? "on" : ""}"></i>`).join("")}</div>
        ${step < steps.length - 1 ? `<button class="btn ghost" data-ob="skip">Passer</button>` : ""}
        ${step ? `<button class="btn ghost" data-ob="back">Retour</button>` : ""}
        <button class="btn primary" data-ob="next">${step === 0 ? "Commencer" : step === steps.length - 1 ? "C'est parti" : "Suivant"}</button></div>`, "onboard");
    card.onclick = async (e) => {
      const f = e.target.closest("[data-obf]");
      if (f) { $$(".ob-fmts button").forEach((b) => b.classList.toggle("on", b === f)); return; }
      const a = e.target.closest("[data-ob]")?.dataset.ob; if (!a) return;
      if (a === "pick") {
        try { const r = await api("/api/pick-folder", { method: "POST" }); if (r.path) $("#ob-dir").value = r.path; }
        catch { toast("Sélecteur indisponible", "Saisis le chemin à la main.", "bad"); }
        return;
      }
      if (a === "ext") { await saveSettings({ onboarded: true }); closeModal(); go("settings"); openExtGuide(); return; }
      if (a === "skip") return finish();
      if (a === "back") { step--; return render(); }
      if (step === 1) {   // save folder + format before moving on
        const chosen = $(".ob-fmts button.on")?.dataset.obf || S.settings.format;
        const q = FORMATS.find((x) => x.id === chosen).q[0][0];
        if (!(await saveSettings({ output_dir: $("#ob-dir").value.trim(), format: chosen, quality: q }))) return;
        renderFormatBar(); fillSettings(); S.libDirty = true;
      }
      if (step === steps.length - 1) return finish();
      step++; render();
    };
  };
  render();
}

/* ───────────── Bug report ───────────── */
async function openReport(jobId = null) {
  const c = openModal(`<h4>Signaler un problème</h4>
    <p>Rien n'est envoyé automatiquement : le rapport s'ouvre sur GitHub, où tu le relis avant de cliquer sur « Submit ». Ton nom d'utilisateur est masqué dans les chemins.</p>
    <textarea id="rep-desc" placeholder="Que s'est-il passé ? Qu'attendais-tu ? (ex : le titre X se télécharge sans pochette)"></textarea>
    <pre id="rep-preview">Préparation du rapport…</pre>
    <div class="actions"><button class="btn ghost" data-r="close">Annuler</button><button class="btn ghost" data-r="copy">Copier</button><button class="btn primary" data-r="open">${ico("external")} Ouvrir sur GitHub</button></div>`, "report");
  let timer;
  const refresh = async () => {
    try { const r = await api("/api/report", { method: "POST", body: { description: $("#rep-desc").value, job_id: jobId } }); $("#rep-preview").textContent = r.body; }
    catch (err) { $("#rep-preview").textContent = err.message; }
  };
  $("#rep-desc").addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(refresh, 400); });
  refresh();
  $("#rep-desc").focus();
  c.onclick = async (e) => {
    const a = e.target.closest("[data-r]")?.dataset.r; if (!a) return;
    if (a === "close") closeModal();
    if (a === "copy") {
      try { await navigator.clipboard.writeText($("#rep-preview").textContent); toast("Rapport copié", "", "ok"); }
      catch { toast("Copie impossible", "Sélectionne le texte et fais Ctrl+C", "bad"); }
    }
    if (a === "open") {
      try { await api("/api/report/open", { method: "POST", body: { description: $("#rep-desc").value, job_id: jobId } }); closeModal(); toast("Rapport ouvert dans ton navigateur", "Relis-le puis clique sur « Submit new issue »", "ok"); }
      catch (err) { toast("Impossible d'ouvrir le navigateur", err.message, "bad"); }
    }
  };
}
$("#report-btn").onclick = () => openReport();
$("#log-btn").onclick = () => api("/api/log/open", { method: "POST" }).catch((err) => toast("Journal introuvable", err.message, "bad"));

/* ───────────── Chrome extension & window focus ───────────── */
/* Extension: Chrome forbids silent installs, so a guide walks through the 3 clicks
   and turns green as soon as the extension says hello to the app. */
let extPoll;
function setExtStatus(d) {
  const st = $("#ext-status");
  st.classList.toggle("on", !!d.connected);
  st.textContent = d.connected ? `Extension connectée${d.version ? ` (v${d.version})` : ""}` : "Extension non détectée";
}
async function refreshExt() {
  try { const d = await api("/api/extension"); $("#ext-path").value = d.path; setExtStatus(d); return d; } catch { return {}; }
}
function openExtGuide() {
  const path = $("#ext-path").value;
  const c = openModal(`
    <div class="guide-head"><div class="gi">${ico("puzzle")}</div><div><h4>Ajouter l'extension Chrome</h4></div></div>
    <p>Chrome n'autorise aucun logiciel à installer une extension tout seul (protection anti-virus). Trois clics suffisent :</p>
    <div class="gsteps">
      <div class="gstep"><div><b>Ouvre la page des extensions</b><small>Ou tape <code>chrome://extensions</code> dans Chrome.</small>
        <div class="row"><button class="btn primary" data-g="browser">${ico("external")} Ouvrir dans Chrome</button></div></div></div>
      <div class="gstep"><div><b>Active le « Mode développeur »</b><small>L'interrupteur se trouve en haut à droite de la page.</small></div></div>
      <div class="gstep"><div><b>Glisse le dossier de l'extension dans la page</b><small>Ou clique sur « Charger l'extension non empaquetée » et colle ce chemin dans la barre d'adresse de la fenêtre :</small>
        <div class="row"><input class="input" id="g-path" readonly value="${esc(path)}"><button class="btn ghost" data-g="copy">Copier</button><button class="btn ghost" data-g="folder">${ico("folder")} Ouvrir le dossier</button></div></div></div>
    </div>
    <div class="gwait" id="g-wait"><i class="spin"></i>En attente de l'extension…</div>
    <div class="actions" style="justify-content:flex-end;margin-top:16px"><button class="btn ghost" data-g="close">Fermer</button></div>`, "guide");
  c.onclick = async (e) => {
    const g = e.target.closest("[data-g]")?.dataset.g; if (!g) return;
    if (g === "browser") api("/api/extension/browser", { method: "POST" }).catch((err) => toast("Chrome introuvable", err.message, "bad"));
    if (g === "folder") api("/api/extension/open", { method: "POST" }).catch((err) => toast("Impossible d'ouvrir", err.message, "bad"));
    if (g === "copy") {
      const inp = $("#g-path"); inp.select();
      try { await navigator.clipboard.writeText(inp.value); } catch { document.execCommand("copy"); }
      toast("Chemin copié", "Colle-le dans la fenêtre de Chrome", "ok");
    }
    if (g === "close") { clearInterval(extPoll); closeModal(); }
  };
  clearInterval(extPoll);
  extPoll = setInterval(async () => {
    if ($("#modal").hidden) return clearInterval(extPoll);
    const d = await refreshExt();
    if (d.connected) {
      clearInterval(extPoll);
      const w = $("#g-wait");
      if (w) { w.className = "gwait ok"; w.innerHTML = `${ico("check")} Extension connectée ! Ouvre une vidéo YouTube : le bouton « Télécharger » apparaît sous le lecteur.`; }
    }
  }, 2000);
}
$("#ext-guide").onclick = openExtGuide;

setInterval(refreshExt, 60000);
$("#ext-open").onclick = () => api("/api/extension/open", { method: "POST" }).catch((err) => toast("Impossible d'ouvrir", err.message, "bad"));
$("#ext-path").onclick = (e) => e.target.select();
const reportFocus = () => api("/api/ui-state", { method: "POST", body: { focused: document.hasFocus() && !document.hidden } }).catch(() => {});
["focus", "blur"].forEach((ev) => window.addEventListener(ev, reportFocus));
document.addEventListener("visibilitychange", reportFocus);
setInterval(reportFocus, 20000);

/* ───────────── Boot ───────────── */

(async function boot() {
  hydrateIcons();
  renderHomeEmpty();
  try {
    const st = await api("/api/status");
    S.settings = st.settings;
    S.desktop = st.desktop || {};
    $("#sw-tray").hidden = !S.desktop.tray;
    $("#sw-autostart").hidden = !S.desktop.autostart_supported;
    if (S.desktop.autostart_supported) S.settings.autostart = !!S.desktop.autostart;   // the registry is the truth
    $("#version").textContent = `yt-dlp ${st.ytdlp}`;
    $("#ffmpeg-state").className = `dot ${st.ffmpeg ? "ok" : "bad"}`;
    $("#ffmpeg-state").title = st.ffmpeg ? "FFmpeg détecté" : "FFmpeg manquant";
    if (!st.ffmpeg) {
      $("#omnibox").insertAdjacentHTML("beforebegin", `<div class="banner">${ico("alert")}<div><b>FFmpeg introuvable.</b> Il est nécessaire pour convertir en MP3/FLAC et intégrer les pochettes. Windows : <code>winget install ffmpeg</code> · macOS : <code>brew install ffmpeg</code> · Linux : <code>sudo apt install ffmpeg</code></div></div>`);
    }
    if (!st.js_runtime) {
      $("#omnibox").insertAdjacentHTML("beforebegin", `<div class="banner">${ico("alert")}<div><b>Moteur JavaScript manquant.</b> YouTube en exige un pour fonctionner correctement. Installe <b>Deno</b> (recommandé) : Windows <code>winget install DenoLand.Deno</code> · macOS <code>brew install deno</code> · Linux <code>curl -fsSL https://deno.land/install.sh | sh</code> — ou Node.js.</div></div>`);
    }
  } catch (err) { toast("Serveur injoignable", err.message, "bad"); }
  renderFormatBar();
  fillSettings();
  connectEvents();
  reportFocus();
  const ext = await refreshExt();
  if (ext.show_guide || location.hash === "#extension") { go("settings"); openExtGuide(); }
  else if (S.settings.onboarded === false) startOnboarding();
  loadUpdate();
  loadAppUpdate();
  setTimeout(() => { loadUpdate(); loadAppUpdate(); }, 8000);
  setInterval(() => loadAppUpdate(), 3 * 3600 * 1000);   // the background check runs a few seconds after start
  if (document.fonts) document.fonts.ready.then(movePill);
})();
$(".brand").style.cursor = "pointer";
$(".brand").addEventListener("click", () => { go("home"); S.results = null; omni.value = ""; omni.dispatchEvent(new Event("input")); renderHomeEmpty(); });
