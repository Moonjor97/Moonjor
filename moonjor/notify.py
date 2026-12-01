"""Desktop notifications: Windows toasts (winotify), macOS (osascript), Linux (notify-send)."""
from __future__ import annotations

import platform
import shutil
import subprocess
import threading
from pathlib import Path

APP_ID = "Moonjor"   # must match the AppUserModelID of the Start-menu shortcut (installer)
SYSTEM = platform.system()
sent: list[dict] = []   # last notifications (for tests / debugging)


def show(title: str, body: str, image: str | None = None, folder: str | None = None, file: str | None = None):
    sent.append({"title": title, "body": body, "image": image, "folder": folder})
    del sent[:-50]
    threading.Thread(target=_show, args=(title, body, image, folder, file), daemon=True).start()


def _show(title, body, image, folder, file):
    try:
        if SYSTEM == "Windows":
            from winotify import Notification, audio
            n = Notification(app_id=APP_ID, title=title, msg=body, icon=image or "", duration="short")
            n.set_audio(audio.Default, loop=False)
            if file:
                n.add_actions(label="Écouter", launch=Path(file).as_uri())
            if folder:
                n.add_actions(label="Ouvrir le dossier", launch=Path(folder).as_uri())
            n.show()
        elif SYSTEM == "Darwin":
            esc = lambda s: s.replace("\\", "\\\\").replace('"', '\\"')  # noqa: E731
            subprocess.run(["osascript", "-e", f'display notification "{esc(body)}" with title "{esc(title)}"'],
                           timeout=10, capture_output=True)
        elif shutil.which("notify-send"):
            cmd = ["notify-send", "-a", APP_ID, title, body]
            if image:
                cmd[1:1] = ["-i", image]
            subprocess.run(cmd, timeout=10, capture_output=True)
    except Exception:
        pass  # notifications are a nicety, never fatal
