"""Moonjor local web server (binds to 127.0.0.1 only)."""
from __future__ import annotations

import base64
import io
import json
import os
import platform
import subprocess
from pathlib import Path

from flask import Flask, Response, abort, jsonify, request, send_file, send_from_directory

import sys
import threading
import time

from werkzeug.exceptions import HTTPException

from . import __version__, app_update, core, desktop, diagnostics, lyrics, studio, tags, updater
from .paths import EXTENSION_DIR, FROZEN, STATIC

app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024   # covers are sent as base64: keep requests bounded
ALLOWED_HOSTS = {"127.0.0.1", "localhost"}


@app.before_request
def only_local():
    """Only this computer may drive Moonjor.

    - Host must be 127.0.0.1/localhost (DNS-rebinding protection).
    - A web page from another site must not be able to trigger actions: cross-site requests
      carry an Origin header (refused unless it is Moonjor itself or a browser extension), and
      every state-changing request must be JSON, which browsers cannot send cross-site without a
      CORS pre-flight that Moonjor never approves."""
    host = (request.host or "").rsplit(":", 1)[0].strip("[]")
    if host not in ALLOWED_HOSTS:
        abort(403)
    origin = request.headers.get("Origin")
    if origin and origin != "null":
        o_host = origin.split("://", 1)[-1].split("/", 1)[0].rsplit(":", 1)[0]
        if not (origin.startswith(("chrome-extension://", "moz-extension://", "extension://"))
                or (origin.startswith("http://") and o_host in ALLOWED_HOSTS)):
            abort(403)
    if request.method in ("POST", "PUT", "PATCH", "DELETE") and not request.is_json:
        # Raw file uploads use application/octet-stream: like JSON, a web page from another
        # site cannot send that type without a CORS pre-flight, which Moonjor never approves.
        if not (request.path == "/api/studio/upload" and request.mimetype == "application/octet-stream"):
            return err("Requête refusée : JSON attendu", 415)


def err(msg: str, code: int = 400):
    return jsonify({"error": msg}), code


@app.errorhandler(Exception)
def on_error(e):
    """Unexpected bug: log it with its traceback, answer with a readable message."""
    if isinstance(e, HTTPException):
        return e
    diagnostics.log.exception("Erreur interne sur %s", request.path)
    diagnostics.record_error("Erreur interne", f"{e.__class__.__name__}: {e}", request.path)
    return err(f"Erreur interne ({e.__class__.__name__}). Tu peux la signaler depuis Réglages → Aide.", 500)


@app.get("/")
def index():
    return send_from_directory(STATIC, "index.html")


@app.get("/static/<path:name>")
def static_files(name):
    return send_from_directory(STATIC, name)


@app.get("/api/status")
def status():
    import yt_dlp
    return jsonify({"app": "moonjor", "version": __version__, "frozen": FROZEN, "ffmpeg": core.ffmpeg_available(), "js_runtime": next(iter(core.js_runtimes()), None),
                    "ytdlp": yt_dlp.version.__version__,
                    "desktop": {"tray": desktop.tray_state["running"], "tray_error": desktop.tray_state["error"], "autostart_supported": desktop.autostart_supported(),
                                "autostart": desktop.is_autostart()},
                    "settings": core.get_settings()})


@app.get("/api/search")
def api_search():
    q = (request.args.get("q") or "").strip()
    if not q:
        return jsonify([])
    try:
        limit = max(1, min(50, int(request.args.get("limit", 24))))
    except ValueError:
        limit = 24
    try:
        return jsonify(core.search(q, limit))
    except Exception as e:  # noqa: BLE001
        return err(core.friendly_error(e), 502)


@app.post("/api/info")
def api_info():
    url = (request.json or {}).get("url", "").strip()
    if not url:
        return err("URL manquante")
    try:
        return jsonify(core.get_info(url))
    except Exception as e:  # noqa: BLE001
        diagnostics.record_error("Analyse du lien", core.friendly_error(e), url, str(e))
        return err(core.friendly_error(e), 502)


@app.post("/api/download")
def api_download():
    body = request.json or {}
    items = [it for it in (body.get("items") or []) if isinstance(it, dict) and isinstance(it.get("url"), str) and it["url"].strip()]
    opts = body.get("options") if isinstance(body.get("options"), dict) else {}
    if not items:
        return err("Rien à télécharger")
    jobs = [core.queue.add(it["url"].strip(), {**opts, **(it.get("options") if isinstance(it.get("options"), dict) else {})}, it).id
            for it in items[:2000]]
    return jsonify({"jobs": jobs})


@app.get("/api/jobs")
def api_jobs():
    return jsonify(core.queue.snapshot())


@app.post("/api/jobs/<job_id>/cancel")
def api_cancel(job_id):
    core.queue.cancel(job_id)
    return jsonify(ok=True)


@app.post("/api/jobs/<job_id>/retry")
def api_retry(job_id):
    core.queue.retry(job_id)
    return jsonify(ok=True)


@app.post("/api/jobs/clear")
def api_clear():
    core.queue.clear()
    return jsonify(ok=True)


@app.get("/api/events")
def api_events():
    def stream():
        version = -1
        while True:
            v = core.queue.wait(version)
            if v != version:
                version = v
                yield f"data: {json.dumps(core.queue.snapshot())}\n\n"
            else:
                yield ": ping\n\n"
    return Response(stream(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.route("/api/settings", methods=["GET", "POST"])
def api_settings():
    if request.method == "POST":
        body = dict(request.json or {})
        try:
            if "autostart" in body:   # apply to Windows first, store what really happened
                body["autostart"] = desktop.set_autostart(core._clean_setting("autostart", body["autostart"]))
            return jsonify(core.update_settings(body))
        except (ValueError, TypeError) as e:
            return err(str(e) or "Valeur invalide")
        except OSError as e:
            return err(f"Registre Windows inaccessible : {e}", 500)
    return jsonify(core.get_settings())


@app.get("/api/history")
def api_history():
    items = list(core.history_store.data)
    return jsonify([{**h, "exists": bool(h.get("filepath")) and os.path.isfile(h["filepath"])} for h in items])


@app.delete("/api/history")
def api_history_clear():
    core.history_store.data = []
    core.history_store.save()
    return jsonify(ok=True)


@app.get("/api/library")
def api_library():
    return jsonify(core.library())


@app.get("/api/file")
def api_file():
    p = core.safe_library_path(request.args.get("path", ""))
    if not p:
        abort(404)
    return send_file(p, conditional=True, as_attachment=request.args.get("dl") == "1")


@app.get("/api/cover")
def api_cover():
    p = core.safe_library_path(request.args.get("path", ""))
    data = core.embedded_cover(p) if p else None
    if not data:
        abort(404)
    resp = send_file(io.BytesIO(data), mimetype="image/jpeg")
    resp.headers["Cache-Control"] = "max-age=86400"
    return resp


@app.delete("/api/file")
def api_file_delete():
    p = core.safe_library_path((request.json or {}).get("path", ""))
    if not p:
        return err("Fichier introuvable", 404)
    try:
        p.unlink()
    except PermissionError:
        return err(BUSY, 409)
    for side in (p.with_suffix(".lrc"),):   # sidecar lyrics go with the track
        side.unlink(missing_ok=True)
    return jsonify(ok=True)


@app.post("/api/open")
def api_open():
    """Open the output folder (or reveal a file) in the OS file manager."""
    target = (request.json or {}).get("path")
    root = Path(os.path.expanduser(core.get_settings()["output_dir"]))
    try:
        root.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        return err(f"Dossier inaccessible : {e}", 500)
    p = core.safe_library_path(target) if target else None
    return _open_in_file_manager(p.parent if p else root, p)


def _open_in_file_manager(folder: Path, p: Path | None):
    try:
        system = platform.system()
        if system == "Windows":
            if p:
                subprocess.Popen(["explorer", "/select,", str(p)])
            else:
                os.startfile(folder)  # type: ignore[attr-defined]
        elif system == "Darwin":
            subprocess.Popen(["open", "-R", str(p)] if p else ["open", str(folder)])
        else:
            subprocess.Popen(["xdg-open", str(folder)])
    except Exception as e:  # noqa: BLE001
        return err(str(e), 500)
    return jsonify(ok=True)


@app.post("/api/pick-folder")
def api_pick_folder():
    """Native folder picker (tkinter) — runs on the local machine."""
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        folder = filedialog.askdirectory(initialdir=core.get_settings()["output_dir"])
        root.destroy()
    except Exception as e:  # noqa: BLE001
        return err(f"Sélecteur indisponible : {e}", 500)
    return jsonify({"path": folder or None})


# ── Chrome extension / bare URLs ───────────────────────────────────────────
@app.post("/api/enqueue-url")
def api_enqueue_url():
    body = request.json or {}
    url = (body.get("url") or "").strip()
    if not url.startswith(("http://", "https://")):
        return err("URL invalide")
    try:
        return jsonify(core.enqueue_url(url, dict(body.get("options") or {}), body.get("meta") or {}))
    except Exception as e:  # noqa: BLE001
        return err(core.friendly_error(e), 502)


EXT_STATE = {"guide": False, "seen": 0.0, "version": None}


@app.get("/api/extension")
def api_extension():
    guide, EXT_STATE["guide"] = EXT_STATE["guide"], False   # the install guide is shown once
    return jsonify({"path": str(EXTENSION_DIR), "exists": EXTENSION_DIR.is_dir(), "show_guide": guide,
                    "connected": time.time() - EXT_STATE["seen"] < 120, "version": EXT_STATE["version"]})


@app.post("/api/extension/hello")
def api_extension_hello():
    """Called by the Chrome extension so the app can show that it is installed."""
    EXT_STATE["seen"] = time.time()
    EXT_STATE["version"] = str((request.json or {}).get("version") or "")[:20]
    return jsonify(ok=True)


@app.post("/api/extension/guide")
def api_extension_guide():
    EXT_STATE["guide"] = True
    return jsonify(ok=True)


@app.post("/api/extension/browser")
def api_extension_browser():
    from . import browser_ext
    if not browser_ext.open_extensions_page():
        return err("Chrome introuvable : ouvre-le et tape chrome://extensions", 404)
    return jsonify(ok=True)


@app.post("/api/extension/open")
def api_extension_open():
    if not EXTENSION_DIR.is_dir():
        return err("Dossier de l'extension introuvable", 404)
    return _open_in_file_manager(EXTENSION_DIR, None)


# ── UI focus (desktop notifications only when the window is in background) ──
@app.post("/api/ui-state")
def api_ui_state():
    core.queue.ui_state(bool((request.json or {}).get("focused")))
    return jsonify(ok=True)


# ── Lyrics ─────────────────────────────────────────────────────────────────
@app.get("/api/lyrics")
def api_lyrics():
    p = core.safe_library_path(request.args.get("path", ""))
    if not p:
        abort(404)
    data = lyrics.read(p)
    data["lines"] = lyrics.parse_lrc(data["synced"]) if data.get("synced") else []
    return jsonify(data)


@app.post("/api/lyrics")
def api_lyrics_fetch():
    """Look lyrics up online for a file already in the library and store them."""
    import mutagen
    p = core.safe_library_path((request.json or {}).get("path", ""))
    if not p:
        return err("Fichier introuvable", 404)
    f = mutagen.File(p, easy=True)
    tag = lambda k: (f.get(k) or [""])[0] if f is not None and f.tags is not None else ""  # noqa: E731
    title = tag("title") or p.stem.split(" - ", 1)[-1]
    artist = tag("artist") or (p.stem.split(" - ", 1)[0] if " - " in p.stem else "")
    try:
        res = lyrics.fetch(artist, title, tag("album") or None, f.info.length if f is not None else None)
    except Exception as e:  # noqa: BLE001
        return err(f"Service de paroles injoignable : {e}", 502)
    if not res or not (res.get("plain") or res.get("synced")):
        return err("Aucune parole trouvée pour ce titre", 404)
    if res.get("plain"):
        lyrics.embed(p, res["plain"])
    if res.get("synced"):
        lyrics.write_lrc(p, res["synced"], artist, title)
    data = lyrics.read(p)
    data["lines"] = lyrics.parse_lrc(data["synced"]) if data.get("synced") else []
    return jsonify(data)


# ── yt-dlp updates & restart ───────────────────────────────────────────────
@app.get("/api/update")
def api_update_status():
    if not updater.state["checked"]:
        threading.Thread(target=updater.check, daemon=True).start()
    return jsonify(updater.status())


@app.post("/api/update/check")
def api_update_check():
    return jsonify(updater.check(force=True))


@app.post("/api/update/install")
def api_update_install():
    return jsonify(updater.install())


# ── Tag editor ─────────────────────────────────────────────────────────────
BUSY = "Fichier en cours d'utilisation : arrête la lecture puis réessaie"


@app.get("/api/tags")
def api_tags():
    p = core.safe_library_path(request.args.get("path", ""))
    if not p:
        abort(404)
    return jsonify({**tags.read(p), "has_cover": core.embedded_cover(p) is not None})


@app.post("/api/tags")
def api_tags_write():
    body = request.json or {}
    p = core.safe_library_path(body.get("path", ""))
    if not p:
        return err("Fichier introuvable", 404)
    fields = body.get("fields") if isinstance(body.get("fields"), dict) else {}
    cover = None
    if body.get("cover"):
        raw = str(body["cover"]).split(",", 1)[-1]
        try:
            data = base64.b64decode(raw, validate=True)
        except Exception:
            return err("Image invalide")
        try:
            cover = tags.square_jpeg(data)
        except ValueError as e:
            return err(str(e))
    try:
        tags.write(p, fields, cover)
        new = p
        if body.get("rename") and str(fields.get("title") or "").strip():
            new = tags.rename_to_tags(p, str(fields.get("artist") or "").strip(), str(fields["title"]).strip())
    except ValueError as e:
        return err(str(e))
    except PermissionError:
        return err(BUSY, 409)
    core.update_history_file(str(p), str(new), {k: str(v).strip() for k, v in fields.items() if isinstance(v, str)})
    return jsonify({"path": str(new), "tags": tags.read(new), "renamed": new != p})


# ── Studio: import & remaster ──────────────────────────────────────────────
UPLOAD_LIMIT = 1024 ** 3   # 1 Go per file


def _library_root() -> Path:
    return Path(os.path.expanduser(core.get_settings()["output_dir"]))


@app.get("/api/studio")
def api_studio():
    return jsonify({"presets": [{"id": k, "name": v["name"], "desc": v["desc"]} for k, v in studio.PRESETS.items()],
                    "intensities": list(studio.INTENSITY), "outputs": studio.OUTPUTS,
                    "folder": studio.IMPORT_FOLDER, "extensions": sorted(studio.AUDIO_EXT)})


@app.post("/api/studio/import")
def api_studio_import():
    """Native « open files » dialog, then copy the chosen files into the library."""
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        exts = " ".join(f"*{e}" for e in sorted(studio.AUDIO_EXT))
        paths = filedialog.askopenfilenames(title="Importer des musiques dans Moonjor",
                                            filetypes=[("Fichiers audio", exts), ("Tous les fichiers", "*.*")])
        root.destroy()
    except Exception as e:  # noqa: BLE001
        return err(f"Sélecteur de fichiers indisponible : {e}", 500)
    if not paths:
        return jsonify({"imported": [], "skipped": []})
    try:
        return jsonify(studio.import_files(list(paths), _library_root()))
    except OSError as e:
        return err(f"Copie impossible : {e}", 500)


@app.put("/api/studio/upload")
def api_studio_upload():
    """A file dropped on the window: its bytes arrive raw, saved into the « Importés » folder."""
    request.max_content_length = UPLOAD_LIMIT   # audio files are bigger than the app's 25 Mo default
    name = studio.safe_filename(request.args.get("name", ""))
    if not name or Path(name).suffix.lower() not in studio.AUDIO_EXT:
        return err("Format non pris en charge (MP3, M4A, FLAC, OPUS, OGG, WAV, AAC)")
    size = request.content_length or 0
    if size > UPLOAD_LIMIT:
        return err("Fichier trop gros (1 Go maximum)", 413)
    try:
        dest = studio.free_dest(studio.import_dir(_library_root()), name)
        part = dest.with_name(dest.name + ".part")
        written = 0
        with open(part, "wb") as f:
            while chunk := request.stream.read(1024 * 1024):
                written += len(chunk)
                if written > UPLOAD_LIMIT:
                    raise ValueError("Fichier trop gros (1 Go maximum)")
                f.write(chunk)
        if not written:
            raise ValueError("Fichier vide")
        os.replace(part, dest)
    except ValueError as e:
        part.unlink(missing_ok=True)
        return err(str(e))
    except OSError as e:
        return err(f"Enregistrement impossible : {e}", 500)
    return jsonify({"imported": [str(dest)], "skipped": []})


def _studio_paths(raw) -> list[Path]:
    paths = []
    for p in raw if isinstance(raw, list) else []:
        safe = core.safe_library_path(str(p))
        if safe and safe.suffix.lower() in studio.AUDIO_EXT:
            paths.append(safe)
    return paths


@app.post("/api/studio/preview")
def api_studio_preview():
    body = request.json or {}
    paths = _studio_paths([body.get("path")])
    if not paths:
        return err("Morceau introuvable dans la bibliothèque", 404)
    try:
        return jsonify(studio.preview(paths[0], str(body.get("preset")), str(body.get("intensity") or "normal")))
    except ValueError as e:
        return err(str(e))
    except RuntimeError as e:
        return err(str(e), 500)


@app.get("/api/studio/preview/<pid>/<which>")
def api_studio_preview_file(pid, which):
    p = studio.preview_file(pid, which)
    if not p:
        abort(404)
    return send_file(p, mimetype="audio/wav", conditional=True)


@app.post("/api/studio/remaster")
def api_studio_remaster():
    body = request.json or {}
    paths = _studio_paths(body.get("paths"))
    if not paths:
        return err("Choisis au moins un morceau de ta bibliothèque")
    try:
        ids = core.enqueue_remaster([str(p) for p in paths[:500]], str(body.get("preset")),
                                    str(body.get("intensity") or "normal"), str(body.get("output") or "flac"))
    except ValueError as e:
        return err(str(e))
    return jsonify({"jobs": ids})


# ── Bug report & log ───────────────────────────────────────────────────────
def _job_error(job_id):
    job = core.queue.jobs.get(job_id or "")
    if job and job.error:
        raw = next((e["raw"] for e in diagnostics.recent_errors if e.get("url") == job.url), "")
        return {"kind": "Téléchargement", "message": job.error, "url": job.url, "raw": raw}
    return None


@app.post("/api/report")
def api_report():
    body = request.json or {}
    return jsonify(diagnostics.report(str(body.get("description") or "")[:3000], _job_error(body.get("job_id"))))


@app.post("/api/report/open")
def api_report_open():
    """Open the pre-filled GitHub issue in the default browser (the user reviews it there before sending)."""
    import webbrowser
    body = request.json or {}
    rep = diagnostics.report(str(body.get("description") or "")[:3000], _job_error(body.get("job_id")))
    webbrowser.open(rep["url"])
    return jsonify(ok=True, url=rep["url"])


@app.post("/api/log/open")
def api_log_open():
    log = diagnostics.LOG_FILE
    return _open_in_file_manager(log.parent, log if log.exists() else None)


# ── Window (single instance: a second launch brings the window back) ────────
@app.post("/api/window/show")
def api_window_show():
    cb = desktop.hooks.get("show")
    if not cb:
        return jsonify(shown=False)
    cb()
    return jsonify(shown=True)


@app.post("/api/app/quit")
def api_quit():
    """Quit Moonjor cleanly (tray icon removed, window closed)."""
    threading.Timer(0.3, desktop.hooks.get("quit") or _exit_cleanly).start()
    return jsonify(ok=True)


# ── Moonjor itself (GitHub Releases) ───────────────────────────────────────
@app.get("/api/app-update")
def api_app_update():
    if not app_update.state["checked"]:
        threading.Thread(target=app_update.check, daemon=True).start()
    return jsonify(app_update.status())


@app.post("/api/app-update/check")
def api_app_update_check():
    return jsonify(app_update.check(force=True))


@app.post("/api/app-update/download")
def api_app_update_download():
    threading.Thread(target=app_update.download, daemon=True).start()
    time.sleep(0.2)
    return jsonify(app_update.status())


def _exit_cleanly():
    """Quit without leaving a ghost icon in the notification area."""
    desktop.stop_tray()
    os._exit(0)


@app.post("/api/app-update/install")
def api_app_update_install():
    st = app_update.install(exit_app=_exit_cleanly)
    return (jsonify(st), 200) if st["installing"] else (jsonify({**st, "error": st["error"]}), 400)


@app.post("/api/restart")
def api_restart():
    def go():
        time.sleep(0.6)
        # the user asked for the restart from the window: never come back hidden or re-run one-shot actions
        args = [sys.executable] + ([] if FROZEN else [sys.argv[0]]) + [
            a for a in sys.argv[1:] if not a.startswith("moonjor:") and a not in ("--setup-extension", "--minimized")]
        subprocess.Popen(args, env={**os.environ, "MOONJOR_RESTARTED": "1"}, close_fds=True)
        _exit_cleanly()
    threading.Thread(target=go, daemon=True).start()
    return jsonify(ok=True)
