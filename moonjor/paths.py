"""Filesystem locations, valid both from source and from the installed (frozen) app."""
import os
import sys
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)
# Read-only resources (static UI files)
RESOURCES = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
STATIC = RESOURCES / "moonjor" / "static"
# Install directory: bundled tools live in <install>/bin (ffmpeg, ffprobe, deno)
INSTALL_DIR = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent.parent
BIN_DIR = INSTALL_DIR / "bin"
EXTENSION_DIR = INSTALL_DIR / ("chrome-extension" if FROZEN else "extension")
# Per-user data: settings, history, downloaded yt-dlp updates
APP_DIR = Path(os.environ.get("MOONJOR_HOME", Path.home() / ".moonjor"))
UPDATES_DIR = APP_DIR / "updates"
CACHE_DIR = APP_DIR / "cache"


def setup_environment():
    """Make bundled tools visible and load a newer yt-dlp downloaded by the updater."""
    if BIN_DIR.is_dir():
        os.environ["PATH"] = str(BIN_DIR) + os.pathsep + os.environ.get("PATH", "")
    for d in (APP_DIR, UPDATES_DIR, CACHE_DIR):
        d.mkdir(parents=True, exist_ok=True)
    from . import updater
    updater.apply_downloaded_update()
