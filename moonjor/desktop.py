"""Desktop integration: system-tray icon and "start with Windows"."""
from __future__ import annotations

import platform
import sys
import threading

from .paths import FROZEN, STATIC

WINDOWS = platform.system() == "Windows"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE = "Moonjor"

try:  # only on Windows
    import winreg  # type: ignore
except ImportError:  # pragma: no cover
    winreg = None

# Callbacks registered by run.py (window shown/hidden from the HTTP API or the tray)
hooks: dict = {"show": None, "quit": None}
tray_state = {"running": False, "icon": None, "error": None}


# ── start with Windows ─────────────────────────────────────────────────────
def autostart_supported() -> bool:
    return WINDOWS and FROZEN and winreg is not None


def autostart_command() -> str:
    return f'"{sys.executable}" --minimized'


def is_autostart() -> bool:
    if not autostart_supported():
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            value, _ = winreg.QueryValueEx(k, VALUE)
            return bool(value)
    except OSError:
        return False


def set_autostart(enabled: bool) -> bool:
    """Add/remove Moonjor from the current user's startup programs. Returns the new state."""
    if not autostart_supported():
        if enabled:
            raise ValueError("Le démarrage automatique n'est disponible que dans l'application Windows installée")
        return False
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if enabled:
            winreg.SetValueEx(k, VALUE, 0, winreg.REG_SZ, autostart_command())
        else:
            try:
                winreg.DeleteValue(k, VALUE)
            except FileNotFoundError:
                pass
    return is_autostart()


def open_path(path) -> None:
    import os
    import subprocess
    try:
        if WINDOWS:
            os.startfile(str(path))  # type: ignore[attr-defined]
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])
    except OSError:
        pass


# ── tray icon ──────────────────────────────────────────────────────────────
def menu_spec(open_app, open_music, quit_app):
    """(label, callback, is_default) — kept separate from pystray so it can be tested anywhere."""
    return [("Ouvrir Moonjor", open_app, True), ("Ouvrir le dossier de musique", open_music, False),
            None, ("Quitter Moonjor", quit_app, False)]


def _action(cb):
    """pystray only accepts callbacks taking (), (icon) or (icon, item): no extra default argument."""
    def run(icon, item):
        cb()
    return run


def start_tray(open_app, open_music, quit_app):
    """Show the tray icon in a background thread; returns False when unavailable (no pystray/desktop)."""
    try:
        import pystray
        from PIL import Image
    except Exception as e:
        tray_state["error"] = f"import: {e!r}"
        return False
    try:
        image = Image.open(STATIC / "icon.png")
        items = []
        for entry in menu_spec(open_app, open_music, quit_app):
            if entry is None:
                items.append(pystray.Menu.SEPARATOR)
            else:
                label, cb, default = entry
                items.append(pystray.MenuItem(label, _action(cb), default=default))
        icon = pystray.Icon("Moonjor", image, "Moonjor", menu=pystray.Menu(*items))
        threading.Thread(target=icon.run, daemon=True, name="tray").start()
        tray_state.update(running=True, icon=icon, error=None)
        return True
    except Exception as e:
        tray_state["error"] = f"start: {e!r}"
        return False


def set_tray_title(text: str):
    icon = tray_state.get("icon")
    if icon is not None:
        try:
            icon.title = text[:120]
        except Exception:
            pass


def stop_tray():
    icon = tray_state.get("icon")
    if icon is not None:
        try:
            icon.stop()
        except Exception:
            pass
    tray_state.update(running=False, icon=None)
