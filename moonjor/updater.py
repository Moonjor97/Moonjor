"""Keep yt-dlp fresh: YouTube changes often and an old yt-dlp is the #1 cause of failures.

- From source: `pip install -U yt-dlp[default]`.
- Installed app (frozen): pure-Python wheels are downloaded from PyPI into
  ~/.moonjor/updates and put first on sys.path at the next start.
The new version is used after Moonjor restarts."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

from .paths import FROZEN, UPDATES_DIR

PACKAGES = ("yt-dlp", "yt-dlp-ejs")
MANIFEST = UPDATES_DIR / "active.json"
UA = "Moonjor (open-source music downloader)"

state = {"current": None, "latest": None, "checked": None, "installing": False,
         "installed": None, "error": None, "mode": "app" if FROZEN else "pip"}
_lock = threading.Lock()


def vtuple(v: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", v or "0"))


def current_version() -> str:
    import yt_dlp
    return yt_dlp.version.__version__


def _pypi(pkg: str) -> dict:
    req = urllib.request.Request(f"https://pypi.org/pypi/{pkg}/json", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode())


def apply_downloaded_update():
    """Called at startup, before yt_dlp is imported. Frozen app only."""
    if not FROZEN or not MANIFEST.exists():
        return
    try:
        man = json.loads(MANIFEST.read_text())
        bundled = _bundled_version()
        if vtuple(man.get("version")) <= vtuple(bundled):
            return  # the installed app already ships something as new
        for wheel in man.get("wheels", []):
            if Path(wheel).exists():
                sys.path.insert(0, wheel)
    except Exception:
        pass


def _bundled_version() -> str:
    """yt-dlp version shipped inside the app, read without importing it."""
    try:
        from importlib.metadata import version
        return version("yt-dlp")
    except Exception:
        return "0"


def check(force: bool = False) -> dict:
    with _lock:
        state["current"] = current_version()
        if force or not state["checked"] or time.time() - state["checked"] > 6 * 3600:
            try:
                state["latest"] = _pypi("yt-dlp")["info"]["version"]
                state["error"] = None
            except Exception as e:  # offline, proxy…
                state["error"] = f"Vérification impossible : {e}"
            state["checked"] = time.time()
    return status()


def status() -> dict:
    cur = state["current"] or current_version()
    latest = state["latest"]
    target = state["installed"] or cur
    return {**state, "current": cur,
            "update_available": bool(latest and vtuple(latest) > vtuple(target)),
            "restart_required": bool(state["installed"] and vtuple(state["installed"]) > vtuple(cur))}


def install() -> dict:
    """Download/install the latest yt-dlp. Takes effect after restart."""
    with _lock:
        if state["installing"]:
            return status()
        state["installing"], state["error"] = True, None
    try:
        if FROZEN:
            version = _install_wheels()
        else:
            out = subprocess.run([sys.executable, "-m", "pip", "install", "-U", "--disable-pip-version-check",
                                  "yt-dlp[default]"], capture_output=True, text=True, timeout=600)
            if out.returncode != 0:
                raise RuntimeError((out.stderr or out.stdout)[-400:])
            version = subprocess.run([sys.executable, "-c", "import yt_dlp;print(yt_dlp.version.__version__)"],
                                     capture_output=True, text=True).stdout.strip()
        state["installed"] = version
        state["latest"] = state["latest"] or version
    except Exception as e:
        state["error"] = f"Mise à jour impossible : {e}"
    finally:
        state["installing"] = False
    return status()


def _install_wheels() -> str:
    UPDATES_DIR.mkdir(parents=True, exist_ok=True)
    wheels, version = [], None
    for pkg in PACKAGES:
        meta = _pypi(pkg)
        wheel = next((u for u in meta["urls"] if u["packagetype"] == "bdist_wheel" and u["filename"].endswith("none-any.whl")), None)
        if not wheel:
            raise RuntimeError(f"pas de wheel pour {pkg}")
        dest = UPDATES_DIR / wheel["filename"]
        if not dest.exists():
            req = urllib.request.Request(wheel["url"], headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            import hashlib
            if hashlib.sha256(data).hexdigest() != wheel["digests"]["sha256"]:
                raise RuntimeError(f"somme de contrôle invalide pour {pkg}")
            dest.write_bytes(data)
        wheels.append(str(dest))
        if pkg == "yt-dlp":
            version = meta["info"]["version"]
    MANIFEST.write_text(json.dumps({"version": version, "wheels": wheels, "date": time.time()}))
    for old in UPDATES_DIR.glob("*.whl"):  # keep only the active wheels
        if str(old) not in wheels:
            old.unlink(missing_ok=True)
    return version


def auto_update_in_background(enabled: bool):
    def run():
        time.sleep(3)
        st = check(force=True)
        if enabled and st["update_available"]:
            install()
    threading.Thread(target=run, daemon=True).start()
