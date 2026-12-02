"""Moonjor self-update from GitHub Releases.

Release layout (made by .github/workflows/windows-installer.yml on a v* tag):
  tag v1.2.0, asset Moonjor-Setup-1.2.0.exe (+ Moonjor-Setup-1.2.0.exe.sha256)

Flow: check → download (SHA-256 verified) → run the installer silently → it relaunches Moonjor.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

from . import __version__
from .paths import FROZEN, UPDATES_DIR

REPO = os.environ.get("MOONJOR_UPDATE_REPO", "moonjor97/Moonjor")
API = os.environ.get("MOONJOR_UPDATE_API", "https://api.github.com")
UA = f"Moonjor/{__version__}"

state = {
    "current": __version__, "latest": None, "notes": "", "url": None, "published": None,
    "asset": None, "size": None, "sha256": None,
    "checked": None, "error": None,
    "downloading": False, "progress": 0.0, "downloaded": None, "installing": False,
    "can_install": FROZEN and platform.system() == "Windows",
}
_lock = threading.Lock()


def vtuple(v: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", v or "0")[:4])


def _get(url: str, timeout: float = 15):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/vnd.github+json"})
    return urllib.request.urlopen(req, timeout=timeout)


def status() -> dict:
    latest = state["latest"]
    return {**state, "update_available": bool(latest and vtuple(latest) > vtuple(__version__)),
            "ready": bool(state["downloaded"] and Path(state["downloaded"]).exists())}


def check(force: bool = False) -> dict:
    with _lock:
        if not force and state["checked"] and time.time() - state["checked"] < 6 * 3600:
            return status()
        try:
            with _get(f"{API}/repos/{REPO}/releases/latest") as r:
                rel = json.loads(r.read().decode())
            version = re.sub(r"^[vV]\.?", "", rel.get("tag_name") or "")   # v1.2.0, V1.2.0, V.1.2.0
            assets = rel.get("assets") or []
            exe = next((a for a in assets if re.match(r"Moonjor-Setup-.*\.exe$", a.get("name", ""))), None)
            sha = None
            if exe and str(exe.get("digest", "")).startswith("sha256:"):
                sha = exe["digest"].split(":", 1)[1]
            side = next((a for a in assets if a.get("name") == f"{exe['name']}.sha256"), None) if exe else None
            if exe and not sha and side:
                with _get(side["browser_download_url"]) as r:
                    sha = r.read().decode().split()[0]
            state.update(latest=version, notes=(rel.get("body") or "")[:4000], url=rel.get("html_url"),
                         published=rel.get("published_at"), asset=exe and exe["browser_download_url"],
                         size=exe and exe.get("size"), sha256=sha and sha.lower(), error=None)
        except urllib.error.HTTPError as e:
            state["error"] = None if e.code == 404 else f"GitHub a répondu {e.code}"   # 404: no release yet
        except Exception as e:  # offline…
            state["error"] = f"Vérification impossible : {e.__class__.__name__}"
        state["checked"] = time.time()
    return status()


def download() -> dict:
    """Download the installer of the latest release and verify its SHA-256."""
    st = status()
    if not st["update_available"] or not state["asset"]:
        return st
    if not state["sha256"]:
        state["error"] = "Mise à jour refusée : empreinte SHA-256 absente de la release"
        return status()
    with _lock:
        if state["downloading"]:
            return status()
        state.update(downloading=True, progress=0.0, error=None)
    try:
        UPDATES_DIR.mkdir(parents=True, exist_ok=True)
        dest = UPDATES_DIR / state["asset"].rsplit("/", 1)[-1]
        part = dest.with_suffix(".part")
        h = hashlib.sha256()
        with _get(state["asset"], timeout=60) as r, open(part, "wb") as out:
            total = int(r.headers.get("Content-Length") or state["size"] or 0)
            done = 0
            while chunk := r.read(1 << 16):
                out.write(chunk)
                h.update(chunk)
                done += len(chunk)
                state["progress"] = round(done / total * 100, 1) if total else 0
        if h.hexdigest() != state["sha256"]:
            part.unlink(missing_ok=True)
            raise RuntimeError("le fichier téléchargé ne correspond pas à l'empreinte publiée")
        part.replace(dest)
        for old in UPDATES_DIR.glob("Moonjor-Setup-*.exe"):
            if old != dest:
                old.unlink(missing_ok=True)
        state.update(downloaded=str(dest), progress=100.0)
    except Exception as e:
        state["error"] = f"Téléchargement impossible : {e}"
    finally:
        state["downloading"] = False
    return status()


def installer_command(installer: str) -> list[str]:
    """Silent per-user install over the current one; /RELAUNCH=1 makes the installer restart Moonjor."""
    return [installer, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CURRENTUSER", "/CLOSEAPPLICATIONS",
            "/RELAUNCH=1", f"/LOG={UPDATES_DIR / 'install.log'}"]


def install(exit_app=lambda: os._exit(0)) -> dict:
    st = status()
    if not st["ready"]:
        state["error"] = "Aucune mise à jour téléchargée"
        return status()
    if not state["can_install"]:
        state["error"] = "Installation automatique disponible seulement dans l'application Windows installée"
        return status()
    state["installing"] = True
    flags = 0x00000008 | 0x00000200 if os.name == "nt" else 0   # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    subprocess.Popen(installer_command(state["downloaded"]), creationflags=flags, close_fds=True)
    threading.Timer(1.0, exit_app).start()   # let the HTTP answer go out, then quit so files can be replaced
    return status()


def background_checks(notify_cb=None, every: float = 12 * 3600):
    """Check at startup and twice a day; call notify_cb(version) once per new version."""
    def loop():
        time.sleep(5)
        announced = None
        while True:
            st = check(force=True)
            if st["update_available"] and st["latest"] != announced and notify_cb:
                announced = st["latest"]
                try:
                    notify_cb(st["latest"])
                except Exception:
                    pass
            time.sleep(every)
    threading.Thread(target=loop, daemon=True).start()
