#!/usr/bin/env python3
"""Lance Moonjor : serveur local + fenêtre (pywebview) ou navigateur."""
import argparse
import logging
import socket
import threading
import webbrowser

from moonjor.server import app


def free_port(preferred: int) -> int:
    with socket.socket() as s:
        try:
            s.bind(("127.0.0.1", preferred))
            return preferred
        except OSError:
            s.bind(("127.0.0.1", 0))
            return s.getsockname()[1]


def main():
    ap = argparse.ArgumentParser(description="Moonjor — YouTube music downloader")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--browser", action="store_true", help="ouvrir dans le navigateur au lieu d'une fenêtre")
    ap.add_argument("--headless", action="store_true", help="ne rien ouvrir (serveur seul)")
    args = ap.parse_args()

    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    port = free_port(args.port)
    url = f"http://127.0.0.1:{port}"
    serve = lambda: app.run("127.0.0.1", port, threaded=True, use_reloader=False)  # noqa: E731

    print(f"\n  🌙 Moonjor est lancé → {url}\n  (Ctrl+C pour quitter)\n")
    if args.headless:
        serve()
        return
    if not args.browser:
        try:
            import webview  # pywebview (optionnel)
            threading.Thread(target=serve, daemon=True).start()
            webview.create_window("Moonjor", url, width=1320, height=860, min_size=(900, 620),
                                  background_color="#07060b")
            webview.start()
            return
        except ImportError:
            pass
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    serve()


if __name__ == "__main__":
    main()
