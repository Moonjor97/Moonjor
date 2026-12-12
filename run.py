#!/usr/bin/env python3
"""Lance Moonjor : serveur local + fenêtre (pywebview) ou navigateur.

    python run.py                 fenêtre native si pywebview est installé, sinon navigateur
    python run.py --browser       forcer le navigateur
    python run.py --headless      serveur seul
    Moonjor.exe "moonjor://download?url=https://youtu.be/..."   (lien envoyé par l'extension Chrome)
"""
import argparse
import json
import logging
import os
import socket
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser

for _stream in (sys.stdout, sys.stderr):  # Windows consoles default to cp1252: never crash on accents/emoji
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from moonjor.paths import APP_DIR, setup_environment

setup_environment()  # bundled ffmpeg/deno on PATH + newer yt-dlp if downloaded — before importing yt_dlp
if sys.stdout is None or sys.stderr is None:  # windowed .exe has no console: keep a log instead
    _log = open(APP_DIR / "moonjor.log", "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stdout or _log
    sys.stderr = sys.stderr or _log

DEFAULT_PORT = 8765


def port_is_free(port: int) -> bool:
    with socket.socket() as s:
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def running_instance(port: int):
    """Return the status of a Moonjor already listening on this port, else None."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status", timeout=1.5) as r:
            data = json.loads(r.read())
            return data if data.get("app") == "moonjor" else None
    except Exception:
        return None


def parse_protocol(args) -> str | None:
    """moonjor://download?url=… → the URL to download."""
    for a in args:
        if a.startswith("moonjor:"):
            q = urllib.parse.urlparse(a).query
            return (urllib.parse.parse_qs(q).get("url") or [None])[0]
    return None


def post(port: int, path: str, body: dict):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def main():
    ap = argparse.ArgumentParser(description="Moonjor — YouTube music downloader")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--browser", action="store_true", help="ouvrir dans le navigateur au lieu d'une fenêtre")
    ap.add_argument("--headless", action="store_true", help="ne rien ouvrir (serveur seul)")
    ap.add_argument("--setup-extension", action="store_true", help="assistant d'installation de l'extension Chrome")
    ap.add_argument("--minimized", action="store_true", help="démarrer dans la zone de notification (démarrage avec Windows)")
    args, extra = ap.parse_known_args()
    link_url = parse_protocol(extra + sys.argv[1:])
    restarted = os.environ.pop("MOONJOR_RESTARTED", None) == "1"

    # Single instance: hand over to the running Moonjor (link, guide, show its window) and quit.
    if not restarted and running_instance(args.port):
        if link_url:
            post(args.port, "/api/enqueue-url", {"url": link_url, "options": {}})
        if args.setup_extension:
            from moonjor import browser_ext
            browser_ext.open_helpers()
            post(args.port, "/api/extension/guide", {})
        if not args.headless and not args.minimized:
            try:
                shown = post(args.port, "/api/window/show", {}).get("shown")
            except Exception:
                shown = False
            if not shown and not link_url:
                webbrowser.open(f"http://127.0.0.1:{args.port}")
        return

    port = args.port
    if restarted:  # wait for the previous process to release the port
        for _ in range(50):
            if port_is_free(port):
                break
            time.sleep(0.1)
    if not port_is_free(port):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]

    from moonjor import __version__, app_update, core, desktop, diagnostics, notify, updater
    diagnostics.setup_logging()
    diagnostics.log.info("Moonjor %s démarre (port %s)", __version__, port)
    from moonjor.server import app

    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    url = f"http://127.0.0.1:{port}"
    serve = lambda: app.run("127.0.0.1", port, threaded=True, use_reloader=False)  # noqa: E731
    updater.auto_update_in_background(core.get_settings().get("auto_update", True))
    app_update.background_checks(lambda v: core.get_settings().get("notifications", True) and notify.show(
        "Mise à jour de Moonjor disponible", f"La version {v} est prête : ouvre Moonjor pour l'installer en un clic."))
    if link_url:
        threading.Timer(1.5, lambda: core.enqueue_url(link_url, {})).start()
    if args.setup_extension:
        from moonjor import browser_ext, server as srv
        srv.EXT_STATE["guide"] = True
        threading.Timer(2.0, browser_ext.open_helpers).start()

    print(f"\n  🌙 Moonjor est lancé → {url}\n  (Ctrl+C pour quitter)\n")
    if args.headless:
        serve()
        return
    server = threading.Thread(target=serve, daemon=True)
    server.start()

    window = None
    state = {"quitting": False, "hinted": False}

    def open_app():
        if window is not None:
            window.show()
            try:
                window.restore()
            except Exception:
                pass
        else:
            webbrowser.open(url)

    def quit_app():
        state["quitting"] = True
        desktop.stop_tray()
        if window is not None:
            try:
                window.destroy()
                return
            except Exception:
                pass
        os._exit(0)

    desktop.hooks.update(show=open_app, quit=quit_app)
    tray = desktop.start_tray(open_app, lambda: desktop.open_path(core.get_settings()["output_dir"]), quit_app)

    def tray_status():  # tooltip shows what is going on
        while desktop.tray_state["running"]:
            active = sum(j["status"] in ("queued", "downloading", "processing") for j in core.queue.snapshot())
            desktop.set_tray_title(f"Moonjor · {active} téléchargement{'s' if active > 1 else ''} en cours" if active else "Moonjor")
            time.sleep(3)
    if tray:
        threading.Thread(target=tray_status, daemon=True).start()

    if not args.browser:
        try:
            import webview  # pywebview (optionnel)
            try:
                webview.settings["ALLOW_DOWNLOADS"] = True   # "Enregistrer une copie…" in the library
            except Exception:
                pass
            window = webview.create_window("Moonjor", url, width=1320, height=860, min_size=(900, 620),
                                           background_color="#14131d", hidden=bool(args.minimized and tray))
            window.events.shown += lambda: desktop.style_title_bar(window)

            def on_closing():
                """Closing the window keeps Moonjor in the tray (downloads + Chrome extension keep working)."""
                if tray and core.get_settings().get("tray", True) and not state["quitting"]:
                    window.hide()
                    if not state["hinted"]:
                        state["hinted"] = True
                        notify.show("Moonjor continue en arrière-plan",
                                    "Les téléchargements et l'extension Chrome restent actifs. Clic droit sur l'icône "
                                    "près de l'horloge → Quitter pour fermer complètement.")
                    return False
                return True
            window.events.closing += on_closing
            webview.start()
            desktop.stop_tray()
            return
        except Exception as e:  # pywebview absent or WebView2 missing → browser
            window = None
            print(f"  (fenêtre native indisponible : {e.__class__.__name__}, ouverture du navigateur)")
    if not restarted and not args.minimized:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        while server.is_alive():
            server.join(1)
    except KeyboardInterrupt:
        pass
    desktop.stop_tray()


if __name__ == "__main__":
    main()
