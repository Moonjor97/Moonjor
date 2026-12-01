"""Moonjor core: settings, history, download queue powered by yt-dlp."""
from __future__ import annotations

import json
import os
import re
import shutil
import threading
import time
import uuid
from collections import deque
from pathlib import Path
from typing import Any

import yt_dlp
from yt_dlp.postprocessor.common import PostProcessor
from yt_dlp.utils import download_range_func

from . import lyrics as lyrics_mod
from . import notify
from .paths import APP_DIR, CACHE_DIR

APP_DIR.mkdir(parents=True, exist_ok=True)
SETTINGS_FILE = APP_DIR / "settings.json"
HISTORY_FILE = APP_DIR / "history.json"

AUDIO_FORMATS = {"mp3", "m4a", "flac", "opus", "wav", "ogg"}
VIDEO_FORMATS = {"mp4", "webm", "mkv"}
LYRICS_EXT = {".mp3", ".m4a", ".flac", ".opus", ".ogg"}
MEDIA_EXT = {".mp3", ".m4a", ".flac", ".opus", ".wav", ".ogg", ".mp4", ".webm", ".mkv", ".aac"}
NO_COVER = {"wav"}  # containers where thumbnail embedding is not supported

DEFAULT_SETTINGS: dict[str, Any] = {
    "output_dir": str(Path.home() / "Music" / "Moonjor"),
    "filename_template": "%(artist,uploader)s - %(track,title)s",
    "format": "mp3",
    "quality": "320",          # kbps for audio, max height for video
    "concurrency": 3,
    "embed_thumbnail": True,
    "square_cover": True,
    "embed_metadata": True,
    "parse_artist_title": True,
    "normalize": False,
    "sponsorblock": True,
    "split_chapters": False,
    "playlist_subfolder": True,
    "skip_existing": True,
    "cookies_browser": "",
    "rate_limit": "",
    "accent": "violet",
    "lyrics": True,
    "lyrics_lrc": True,
    "notifications": True,
    "auto_update": True,
}


# ----------------------------------------------------------------------------
# Small JSON stores
# ----------------------------------------------------------------------------
class JsonStore:
    def __init__(self, path: Path, default):
        self.path = path
        self.lock = threading.Lock()
        self.data = default
        if path.exists():
            try:
                self.data = json.loads(path.read_text("utf-8"))
            except Exception:
                pass

    def save(self):
        with self.lock:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), "utf-8")
            tmp.replace(self.path)


settings_store = JsonStore(SETTINGS_FILE, {})
settings_store.data = {**DEFAULT_SETTINGS, **settings_store.data}
history_store = JsonStore(HISTORY_FILE, [])


def get_settings() -> dict:
    return dict(settings_store.data)


def update_settings(patch: dict) -> dict:
    for k, v in patch.items():
        if k in DEFAULT_SETTINGS:
            settings_store.data[k] = v
    settings_store.save()
    queue.resize(int(settings_store.data.get("concurrency", 3)))
    return get_settings()


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def js_runtimes() -> dict:
    """yt-dlp needs a JavaScript runtime to solve YouTube's player challenges."""
    found = {}
    for name in ("deno", "node", "bun", "quickjs"):
        if path := shutil.which(name) or (shutil.which("qjs") if name == "quickjs" else None):
            found[name] = {"path": path}
    return found


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def best_thumb(info: dict) -> str:
    thumbs = info.get("thumbnails") or []
    if thumbs:
        thumbs = sorted(thumbs, key=lambda t: (t.get("width") or 0) * (t.get("height") or 0))
        url = thumbs[-1].get("url")
        if url:
            return url
    if info.get("thumbnail"):
        return info["thumbnail"]
    vid = info.get("id") or ""
    return f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg" if re.fullmatch(r"[\w-]{11}", vid) else ""


def slim(entry: dict) -> dict:
    """Reduce a yt-dlp entry to what the UI needs."""
    vid = entry.get("id")
    url = entry.get("webpage_url") or entry.get("url") or (f"https://www.youtube.com/watch?v={vid}" if vid else "")
    if url and not url.startswith("http") and vid:
        url = f"https://www.youtube.com/watch?v={vid}"
    return {
        "id": vid,
        "url": url,
        "title": entry.get("title") or "Sans titre",
        "channel": (entry.get("channel") or entry.get("uploader") or "").removesuffix(" - Topic"),
        "duration": entry.get("duration"),
        "views": entry.get("view_count"),
        "thumbnail": f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg" if vid and len(vid) == 11 else best_thumb(entry),
    }


class _QuietLogger:
    """Keep yt-dlp from printing to the console; errors surface through exceptions."""
    def debug(self, msg): pass
    def info(self, msg): pass
    def warning(self, msg): pass
    def error(self, msg): pass


def _ydl_base() -> dict:
    s = get_settings()
    opts: dict[str, Any] = {"quiet": True, "no_warnings": True, "noprogress": True, "logger": _QuietLogger()}
    if runtimes := js_runtimes():
        opts["js_runtimes"] = runtimes
    if s.get("cookies_browser"):
        opts["cookiesfrombrowser"] = (s["cookies_browser"],)
    return opts


def search(query: str, limit: int = 24, music: bool = False) -> list[dict]:
    opts = {**_ydl_base(), "extract_flat": True, "skip_download": True}
    target = f"ytsearch{limit}:{query}"
    if music:
        target = f"https://music.youtube.com/search?q={query}#songs"
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(target, download=False)
    return [slim(e) for e in (info.get("entries") or []) if e and e.get("id")][:limit]


def get_info(url: str) -> dict:
    opts = {**_ydl_base(), "extract_flat": "in_playlist", "skip_download": True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    if info.get("_type") == "playlist" or info.get("entries") is not None:
        entries = [slim(e) for e in (info.get("entries") or []) if e]
        return {
            "type": "playlist",
            "title": info.get("title") or "Playlist",
            "channel": info.get("uploader") or info.get("channel") or "",
            "thumbnail": best_thumb(info) or (entries[0]["thumbnail"] if entries else ""),
            "count": len(entries),
            "entries": entries,
            "url": url,
        }
    out = slim(info)
    out.update(
        type="video",
        thumbnail=best_thumb(info),
        description=(info.get("description") or "")[:600],
        likes=info.get("like_count"),
        upload_date=info.get("upload_date"),
        chapters=[{"title": c.get("title"), "start": c.get("start_time")} for c in info.get("chapters") or []],
        artist=info.get("artist") or (info.get("artists") or [None])[0],
        track=info.get("track"),
        album=info.get("album"),
    )
    return out


FRIENDLY_ERRORS = [
    ("confirm you’re not a bot", "YouTube demande une vérification anti-robot. Active « Cookies du navigateur » dans Réglages (en étant connecté à YouTube)."),
    ("confirm you're not a bot", "YouTube demande une vérification anti-robot. Active « Cookies du navigateur » dans Réglages (en étant connecté à YouTube)."),
    ("Sign in to confirm your age", "Vidéo soumise à une limite d'âge : active « Cookies du navigateur » dans Réglages."),
    ("Private video", "Cette vidéo est privée."),
    ("Video unavailable", "Vidéo indisponible (supprimée ou bloquée dans ton pays)."),
    ("members-only", "Vidéo réservée aux membres de la chaîne : active « Cookies du navigateur »."),
    ("ffmpeg not found", "FFmpeg est introuvable : installe-le pour convertir l'audio."),
    ("Unable to download webpage", "Connexion à YouTube impossible. Vérifie ta connexion internet."),
    ("Unable to connect to proxy", "Connexion refusée par un proxy ou un pare-feu. Vérifie ton réseau ou ton VPN."),
    ("Got error: HTTP Error 403", "YouTube a refusé le téléchargement (403). Mets yt-dlp à jour dans Réglages, ou active les cookies du navigateur."),
    ("Requested format is not available", "Format indisponible pour cette vidéo. Mets yt-dlp à jour ou choisis un autre format."),
]


def friendly_error(msg: str) -> str:
    msg = re.sub(r"\x1b\[[0-9;]*m", "", str(msg)).replace("ERROR: ", "").strip()
    for needle, nice in FRIENDLY_ERRORS:
        if needle.lower() in msg.lower():
            return nice
    return msg[:400]


# ----------------------------------------------------------------------------
# Custom post-processor: metadata overrides & "Artist - Title" detection
# ----------------------------------------------------------------------------
TITLE_NOISE = re.compile(
    r"\s*[\(\[](official|officiel|clip|lyrics?|paroles|audio|video|vid[ée]o|music video|visualizer|hd|4k|hq)[^\)\]]*[\)\]]",
    re.I,
)


class TagsPP(PostProcessor):
    def __init__(self, ydl, overrides: dict, parse: bool):
        super().__init__(ydl)
        self.overrides = {k: v for k, v in (overrides or {}).items() if v}
        self.parse = parse

    def run(self, info):
        if self.parse and not info.get("track"):
            title = TITLE_NOISE.sub("", info.get("title") or "").strip()
            m = re.match(r"^(?P<artist>.+?)\s+[-–—|]\s+(?P<title>.+)$", title)
            if m:
                info["artist"] = m.group("artist").strip()
                info["artists"] = [info["artist"]]
                info["track"] = m.group("title").strip()
            else:
                info["track"] = title or info.get("title")
        if info.get("uploader"):
            info["uploader"] = info["uploader"].removesuffix(" - Topic")
        if t := self.overrides.get("title"):
            info["track"] = info["meta_title"] = t
        if a := self.overrides.get("artist"):
            info["artist"] = info["meta_artist"] = a
            info["artists"] = [a]
        if al := self.overrides.get("album"):
            info["album"] = info["meta_album"] = al
        if g := self.overrides.get("genre"):
            info["meta_genre"] = g
        return [], info


class SquareCoverPP(PostProcessor):
    """Centre-crop downloaded thumbnails to 1:1, like an album cover."""

    def run(self, info):
        import subprocess
        for t in info.get("thumbnails") or []:
            path = t.get("filepath")
            if not path or not os.path.exists(path):
                continue
            tmp = f"{path}.square.jpg"
            cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", path, "-vf",
                   "crop='min(iw,ih)':'min(iw,ih)'", "-q:v", "2", "-frames:v", "1", tmp]
            if subprocess.run(cmd, capture_output=True).returncode == 0:
                os.replace(tmp, path)
        return [], info


# ----------------------------------------------------------------------------
# Jobs & queue
# ----------------------------------------------------------------------------
class Cancelled(Exception):
    pass


class Job:
    def __init__(self, url: str, opts: dict, meta: dict):
        self.id = uuid.uuid4().hex[:10]
        self.url = url
        self.opts = opts
        self.title = meta.get("title") or url
        self.channel = meta.get("channel") or ""
        self.thumbnail = meta.get("thumbnail") or ""
        self.duration = meta.get("duration")
        self.status = "queued"   # queued|downloading|processing|done|error|cancelled
        self.progress = 0.0
        self.speed = None
        self.eta = None
        self.size = None
        self.stage = "En attente"
        self.error = None
        self.filepath = None
        self.lyrics = None  # None | "plain" | "synced" | "none"
        self.created = time.time()
        self.cancel_flag = False

    def to_dict(self) -> dict:
        return {
            k: getattr(self, k)
            for k in ("id", "url", "title", "channel", "thumbnail", "duration", "status", "progress",
                      "speed", "eta", "size", "stage", "error", "filepath", "created", "lyrics")
        } | {"format": self.opts.get("format"), "quality": self.opts.get("quality")}


class DownloadQueue:
    def __init__(self, workers: int):
        self.jobs: dict[str, Job] = {}
        self.order: list[str] = []
        self.lock = threading.Lock()
        self.cond = threading.Condition()
        self.version = 0
        self.workers = max(1, workers)
        self.active = 0
        self.pending: deque[Job] = deque()
        self.ui_focused = False
        self.ui_seen = 0.0
        self._notes: list[Job] = []
        self._note_timer: threading.Timer | None = None

    # -- change notification (Server-Sent Events) --
    def bump(self):
        with self.cond:
            self.version += 1
            self.cond.notify_all()

    def wait(self, since: int, timeout: float = 15.0) -> int:
        with self.cond:
            if self.version == since:
                self.cond.wait(timeout)
            return self.version

    def resize(self, n: int):
        self.workers = max(1, min(8, n))
        self._pump()

    def _pump(self):
        with self.lock:
            while self.active < self.workers and self.pending:
                job = self.pending.popleft()
                if job.cancel_flag:
                    continue
                self.active += 1
                threading.Thread(target=self._run, args=(job,), daemon=True).start()

    def snapshot(self) -> list[dict]:
        with self.lock:
            return [self.jobs[i].to_dict() for i in self.order]

    def add(self, url: str, opts: dict, meta: dict) -> Job:
        job = Job(url, opts, meta)
        with self.lock:
            self.jobs[job.id] = job
            self.order.insert(0, job.id)
        self.pending.append(job)
        self._pump()
        self.bump()
        return job

    def cancel(self, job_id: str):
        if job := self.jobs.get(job_id):
            job.cancel_flag = True
            if job.status == "queued":
                job.status, job.stage = "cancelled", "Annulé"
            self.bump()

    def retry(self, job_id: str):
        if (job := self.jobs.get(job_id)) and job.status in ("error", "cancelled"):
            job.status, job.stage, job.error, job.progress, job.cancel_flag = "queued", "En attente", None, 0, False
            self.pending.append(job)
            self._pump()
            self.bump()

    def clear(self):
        with self.lock:
            self.order = [i for i in self.order if self.jobs[i].status in ("queued", "downloading", "processing")]
            self.jobs = {i: self.jobs[i] for i in self.order}
        self.bump()

    # -- worker --
    def _run(self, job: Job):
        try:
            job.status, job.stage = "downloading", "Connexion…"
            self.bump()
            self._download(job)
            job.status, job.stage, job.progress = "done", "Terminé", 100
            add_history(job)
            self._notify(job)
        except Cancelled:
            job.status, job.stage = "cancelled", "Annulé"
        except Exception as e:  # noqa: BLE001
            if job.cancel_flag:
                job.status, job.stage = "cancelled", "Annulé"
            else:
                job.status, job.stage, job.error = "error", "Erreur", friendly_error(e)
                self._notify(job)
        finally:
            with self.lock:
                self.active -= 1
            self._pump()
            self.bump()

    def _download(self, job: Job):
        o = job.opts
        s = get_settings()
        fmt = o.get("format", s["format"])
        quality = str(o.get("quality", s["quality"]))
        outdir = Path(os.path.expanduser(o.get("output_dir") or s["output_dir"]))
        if o.get("playlist_title") and s.get("playlist_subfolder"):
            outdir = outdir / re.sub(r'[\\/:*?"<>|]', "_", o["playlist_title"]).strip()
        outdir.mkdir(parents=True, exist_ok=True)
        # Work in a private temp dir so intermediates never clash with existing files
        workdir = outdir / ".moonjor-tmp" / job.id
        shutil.rmtree(workdir, ignore_errors=True)
        workdir.mkdir(parents=True, exist_ok=True)
        template = o.get("filename_template") or s["filename_template"]
        last_bump = [0.0]

        def hook(d):
            if job.cancel_flag:
                raise Cancelled()
            if d["status"] == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                done = d.get("downloaded_bytes") or 0
                job.progress = round(done / total * 100, 1) if total else job.progress
                job.speed, job.eta, job.size = d.get("speed"), d.get("eta"), total or None
                job.status, job.stage = "downloading", "Téléchargement"
                if time.time() - last_bump[0] > 0.25:
                    last_bump[0] = time.time()
                    self.bump()
            elif d["status"] == "finished":
                job.status, job.stage, job.progress = "processing", "Conversion…", 100
                self.bump()

        def pp_hook(d):
            if job.cancel_flag:
                raise Cancelled()
            if d["status"] == "started":
                names = {
                    "ExtractAudio": "Conversion audio", "FFmpegExtractAudio": "Conversion audio",
                    "EmbedThumbnail": "Ajout de la pochette", "FFmpegMetadata": "Écriture des tags",
                    "SponsorBlock": "SponsorBlock", "ModifyChapters": "Nettoyage des segments",
                    "FFmpegThumbnailsConvertor": "Préparation pochette", "Merger": "Fusion audio/vidéo",
                    "FFmpegMerger": "Fusion audio/vidéo", "FFmpegSplitChapters": "Découpage en chapitres",
                }
                job.status = "processing"
                job.stage = names.get(d.get("postprocessor"), "Traitement…")
                self.bump()
            if d["status"] == "finished" and d.get("info_dict", {}).get("filepath"):
                job.filepath = d["info_dict"]["filepath"]

        ydl_opts: dict[str, Any] = {
            **_ydl_base(),
            "outtmpl": {"default": str(workdir / f"{template}.%(ext)s"),
                        "chapter": str(workdir / "%(title)s" / "%(section_number)02d - %(section_title)s.%(ext)s")},
            "progress_hooks": [hook],
            "postprocessor_hooks": [pp_hook],
            "noplaylist": True,
            "windowsfilenames": True,
            "retries": 5,
            "fragment_retries": 5,
            "concurrent_fragment_downloads": 4,
        }
        if s.get("rate_limit"):
            try:
                from yt_dlp.utils import parse_bytes
                ydl_opts["ratelimit"] = parse_bytes(s["rate_limit"])
            except Exception:
                pass

        pps: list[dict] = []
        pp_args: dict[str, list[str]] = {}
        embed_meta = o.get("embed_metadata", s["embed_metadata"])
        embed_thumb = o.get("embed_thumbnail", s["embed_thumbnail"]) and fmt not in NO_COVER
        square = False

        if o.get("sponsorblock", s["sponsorblock"]):
            pps.append({"key": "SponsorBlock", "categories": ["music_offtopic", "sponsor", "selfpromo", "intro", "outro"], "when": "after_filter"})
            pps.append({"key": "ModifyChapters", "remove_sponsor_segments": ["music_offtopic", "sponsor", "selfpromo"]})

        if fmt in VIDEO_FORMATS:
            h = int(quality) if quality.isdigit() else 1080
            ydl_opts["format"] = f"bestvideo[height<={h}]+bestaudio/best[height<={h}]/best"
            ydl_opts["merge_output_format"] = fmt
        else:
            ydl_opts["format"] = "bestaudio[ext=m4a]/bestaudio/best" if fmt == "m4a" else "bestaudio/best"
            q = int(quality) if quality.isdigit() else 0
            limits = {"mp3": (32, 320), "m4a": (32, 320), "ogg": (64, 320), "opus": (32, 192)}
            if fmt in limits:
                lo, hi = limits[fmt]
                q = min(max(q or hi, lo), hi)
            pps.append({"key": "FFmpegExtractAudio", "preferredcodec": "vorbis" if fmt == "ogg" else fmt,
                        "preferredquality": str(q) if fmt in limits else "0"})
            if o.get("normalize", s["normalize"]):
                pp_args["extractaudio+ffmpeg_o"] = ["-af", "loudnorm=I=-14:TP=-1.5:LRA=11"]

        if o.get("start") or o.get("end"):
            start = float(o.get("start") or 0)
            end = float(o["end"]) if o.get("end") else float("inf")
            ydl_opts["download_ranges"] = download_range_func(None, [(start, end)])
            ydl_opts["force_keyframes_at_cuts"] = True

        if embed_meta:
            pps.append({"key": "FFmpegMetadata", "add_metadata": True, "add_chapters": True})
        if embed_thumb:
            ydl_opts["writethumbnail"] = True
            pps.append({"key": "FFmpegThumbnailsConvertor", "format": "jpg", "when": "before_dl"})
            square = bool(o.get("square_cover", s["square_cover"]) and fmt in AUDIO_FORMATS)
            pps.append({"key": "EmbedThumbnail", "already_have_thumbnail": False})
        if o.get("split_chapters", s["split_chapters"]):
            pps.append({"key": "FFmpegSplitChapters", "force_keyframes": False})

        ydl_opts["postprocessors"] = pps
        if pp_args:
            ydl_opts["postprocessor_args"] = pp_args

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.add_post_processor(TagsPP(ydl, o.get("tags") or {}, s.get("parse_artist_title", True)), when="pre_process")
                if embed_thumb and square:
                    ydl.add_post_processor(SquareCoverPP(ydl), when="before_dl")
                info = ydl.extract_info(job.url, download=True)
            if info:
                job.title = info.get("meta_title") or info.get("track") or info.get("title") or job.title
                job.channel = info.get("artist") or job.channel
                job.thumbnail = job.thumbnail or best_thumb(info)
            job.filepath = self._collect(workdir, outdir, job.filepath, s.get("skip_existing", True))
            if info and o.get("lyrics", s.get("lyrics")) and not o.get("split_chapters", s["split_chapters"]):
                self._add_lyrics(job, info, o, s)
        finally:
            shutil.rmtree(workdir, ignore_errors=True)
            try:
                workdir.parent.rmdir()
            except OSError:
                pass

    def _add_lyrics(self, job: Job, info: dict, o: dict, s: dict):
        path = Path(job.filepath or "")
        if path.suffix.lower() not in LYRICS_EXT:
            return
        job.status, job.stage = "processing", "Recherche des paroles"
        self.bump()
        artist = info.get("meta_artist") or info.get("artist") or (info.get("uploader") or "").removesuffix(" - Topic")
        title = info.get("meta_title") or info.get("track") or info.get("title") or ""
        trimmed = bool(o.get("start") or o.get("end"))
        try:
            res = lyrics_mod.fetch(artist, title, info.get("meta_album") or info.get("album"),
                                   None if trimmed else info.get("duration"))
            job.lyrics = "none"
            if res and res.get("plain"):
                lyrics_mod.embed(path, res["plain"])
                job.lyrics = "plain"
            if res and res.get("synced"):
                job.lyrics = "synced"
                if o.get("lyrics_lrc", s.get("lyrics_lrc", True)):
                    lyrics_mod.write_lrc(path, res["synced"], artist, title)
        except Exception:  # lyrics are optional: never fail the download
            job.lyrics = "none"

    # -- desktop notifications (batched; skipped while the window has focus) --
    def ui_state(self, focused: bool):
        self.ui_focused, self.ui_seen = focused, time.time()

    def _notify(self, job: Job):
        if not get_settings().get("notifications", True):
            return
        if self.ui_focused and time.time() - self.ui_seen < 45:
            return
        with self.lock:
            self._notes.append(job)
            if not self._note_timer:
                self._note_timer = threading.Timer(1.5, self._flush_notes)
                self._note_timer.daemon = True
                self._note_timer.start()

    def _flush_notes(self):
        with self.lock:
            batch, self._notes, self._note_timer = self._notes, [], None
        done = [j for j in batch if j.status == "done"]
        failed = [j for j in batch if j.status == "error"]
        if len(done) == 1:
            j = done[0]
            notify.show("Téléchargement terminé", f"{j.title} · {j.channel}".strip(" ·"),
                        image=cover_for_notification(j), folder=str(Path(j.filepath).parent) if j.filepath else None,
                        file=j.filepath)
        elif done:
            names = ", ".join(j.title for j in done[:3]) + ("…" if len(done) > 3 else "")
            notify.show(f"{len(done)} titres téléchargés", names, image=cover_for_notification(done[0]),
                        folder=str(Path(done[0].filepath).parent) if done[0].filepath else None)
        if failed:
            notify.show("Échec du téléchargement" if len(failed) == 1 else f"{len(failed)} échecs",
                        f"{failed[0].title} : {failed[0].error}" if len(failed) == 1 else ", ".join(j.title for j in failed[:3]))

    @staticmethod
    def _collect(workdir: Path, outdir: Path, hint: str | None, keep_existing: bool) -> str | None:
        """Move finished media from the job's temp dir into the library."""
        main = None
        files = [p for p in workdir.rglob("*") if p.is_file() and p.suffix.lower() in MEDIA_EXT]
        for src in files:
            dest = outdir / src.relative_to(workdir)
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists() and keep_existing:
                src.unlink()
            else:
                shutil.move(str(src), dest)
            if main is None or (hint and Path(hint).name == src.name):
                main = dest
        if not files:
            raise RuntimeError("Aucun fichier produit (vidéo indisponible ?)")
        return str(main)


queue = DownloadQueue(int(settings_store.data.get("concurrency", 3)))


# ----------------------------------------------------------------------------
# History & library
# ----------------------------------------------------------------------------
def cover_for_notification(job: Job) -> str | None:
    if not job.filepath:
        return None
    data = embedded_cover(Path(job.filepath))
    if not data:
        return None
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    for old in sorted(CACHE_DIR.glob("cover-*.jpg"))[:-20]:
        old.unlink(missing_ok=True)
    dest = CACHE_DIR / f"cover-{job.id}.jpg"
    dest.write_bytes(data)
    return str(dest)


def enqueue_url(url: str, opts: dict, meta: dict | None = None) -> dict:
    """Queue a video or a whole playlist from a bare URL (used by the Chrome extension)."""
    m = re.search(r"[?&]list=([\w-]+)", url)
    whole = m and ("/playlist" in url or opts.pop("whole_playlist", False))
    opts.pop("whole_playlist", None)
    if whole:
        list_id = m.group(1)
        # Mixes/radios (RD…) can't be opened as /playlist pages: use the watch URL that carries them
        target = url if list_id.startswith("RD") and "v=" in url else f"https://www.youtube.com/playlist?list={list_id}"
        info = get_info(target)
        ids = [queue.add(e["url"], {**opts, "playlist_title": info["title"]}, e).id for e in info["entries"] if e.get("url")]
        return {"jobs": ids, "playlist": info["title"], "count": len(ids)}
    return {"jobs": [queue.add(url, opts, meta or {}).id], "count": 1}


def add_history(job: Job):
    item = {
        "id": job.id, "url": job.url, "title": job.title, "channel": job.channel,
        "thumbnail": job.thumbnail, "duration": job.duration, "filepath": job.filepath,
        "format": job.opts.get("format"), "date": time.time(),
    }
    history_store.data.insert(0, item)
    del history_store.data[1000:]
    history_store.save()


def library() -> list[dict]:
    root = Path(os.path.expanduser(get_settings()["output_dir"]))
    if not root.exists():
        return []
    by_path = {h.get("filepath"): h for h in history_store.data if h.get("filepath")}
    out = []
    for p in root.rglob("*"):
        if p.is_file() and p.suffix.lower() in MEDIA_EXT and ".moonjor-tmp" not in p.parts:
            st = p.stat()
            h = by_path.get(str(p), {})
            name = p.stem
            artist, _, title = name.partition(" - ") if " - " in name else ("", "", name)
            out.append({
                "path": str(p), "rel": str(p.relative_to(root)), "name": name,
                "title": h.get("title") or title, "artist": h.get("channel") or artist,
                "folder": str(p.parent.relative_to(root)) if p.parent != root else "",
                "ext": p.suffix.lower().lstrip("."), "size": st.st_size, "mtime": st.st_mtime,
                "thumbnail": h.get("thumbnail") or "", "duration": h.get("duration"),
                "video": p.suffix.lower() in (".mp4", ".webm", ".mkv"),
            })
    out.sort(key=lambda x: x["mtime"], reverse=True)
    return out


def safe_library_path(path: str) -> Path | None:
    root = Path(os.path.expanduser(get_settings()["output_dir"])).resolve()
    try:
        p = Path(path).resolve()
        p.relative_to(root)
    except Exception:
        return None
    return p if p.is_file() else None


def embedded_cover(path: Path) -> bytes | None:
    try:
        import mutagen
        f = mutagen.File(path)
        if f is None:
            return None
        tags = f.tags or {}
        if hasattr(f, "pictures") and f.pictures:  # flac
            return f.pictures[0].data
        for k in getattr(tags, "keys", lambda: [])():
            if k.startswith("APIC"):
                return tags[k].data
        if "covr" in tags:  # m4a
            return bytes(tags["covr"][0])
        if "metadata_block_picture" in tags:  # opus/ogg
            import base64
            from mutagen.flac import Picture
            return Picture(base64.b64decode(tags["metadata_block_picture"][0])).data
    except Exception:
        return None
    return None
