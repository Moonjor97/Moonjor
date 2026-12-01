"""Helpers for installing the Chrome extension (Chrome forbids silent installs)."""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
from pathlib import Path

from .paths import EXTENSION_DIR

SYSTEM = platform.system()


def find_browser() -> str | None:
    """Chrome first, then Edge/Brave (they accept Chrome extensions too)."""
    if SYSTEM == "Windows":
        roots = [os.environ.get(k, "") for k in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
        rels = [r"Google\Chrome\Application\chrome.exe", r"BraveSoftware\Brave-Browser\Application\brave.exe",
                r"Microsoft\Edge\Application\msedge.exe"]
        for rel in rels:
            for root in roots:
                p = Path(root) / rel
                if root and p.exists():
                    return str(p)
        return shutil.which("chrome") or shutil.which("msedge")
    if SYSTEM == "Darwin":
        for app in ("Google Chrome", "Brave Browser", "Microsoft Edge"):
            p = Path("/Applications") / f"{app}.app" / "Contents" / "MacOS" / app
            if p.exists():
                return str(p)
        return None
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "brave-browser", "microsoft-edge"):
        if path := shutil.which(name):
            return path
    return None


def open_extensions_page() -> bool:
    browser = find_browser()
    if not browser:
        return False
    page = "edge://extensions" if "msedge" in browser.lower() or "edge" in Path(browser).name.lower() else "chrome://extensions"
    try:
        subprocess.Popen([browser, page])
        return True
    except OSError:
        return False


def open_folder() -> bool:
    if not EXTENSION_DIR.is_dir():
        return False
    try:
        if SYSTEM == "Windows":
            os.startfile(EXTENSION_DIR)  # type: ignore[attr-defined]
        elif SYSTEM == "Darwin":
            subprocess.Popen(["open", str(EXTENSION_DIR)])
        else:
            subprocess.Popen(["xdg-open", str(EXTENSION_DIR)])
        return True
    except OSError:
        return False


def open_helpers():
    open_extensions_page()
    open_folder()
