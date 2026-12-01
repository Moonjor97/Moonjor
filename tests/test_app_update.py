"""Moonjor self-update against a fake GitHub Releases API served locally."""
import hashlib
import http.server
import json
import threading
from pathlib import Path

import pytest

from moonjor import __version__, app_update
from moonjor.server import app

INSTALLER = b"MZ" + b"fake installer " * 5000


class FakeGitHub(http.server.BaseHTTPRequestHandler):
    release = None   # set by tests
    def log_message(self, *a):
        pass

    def do_GET(self):
        base = f"http://127.0.0.1:{self.server.server_address[1]}"
        if self.path.endswith("/releases/latest"):
            if FakeGitHub.release is None:
                self.send_error(404)
                return
            body = json.dumps(FakeGitHub.release(base)).encode()
            ctype = "application/json"
        elif self.path.endswith(".exe"):
            body, ctype = INSTALLER, "application/octet-stream"
        elif self.path.endswith(".sha256"):
            body, ctype = f"{hashlib.sha256(INSTALLER).hexdigest()}  Moonjor-Setup-9.9.9.exe".encode(), "text/plain"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def release(version="9.9.9", digest=True, sidecar=True, tamper=False):
    def make(base):
        sha = hashlib.sha256(INSTALLER + (b"x" if tamper else b"")).hexdigest()
        exe = {"name": f"Moonjor-Setup-{version}.exe", "browser_download_url": f"{base}/dl/Moonjor-Setup-{version}.exe",
               "size": len(INSTALLER)}
        if digest:
            exe["digest"] = f"sha256:{sha}"
        assets = [exe]
        if sidecar:
            assets.append({"name": f"{exe['name']}.sha256", "browser_download_url": f"{base}/dl/{exe['name']}.sha256"})
        return {"tag_name": f"v{version}", "body": "## Nouveautés\n- **Mise à jour** automatique", "html_url": f"{base}/rel",
                "published_at": "2026-12-01T00:00:00Z", "assets": assets}
    return make


@pytest.fixture()
def github(tmp_path, monkeypatch):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeGitHub)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setattr(app_update, "API", f"http://127.0.0.1:{srv.server_address[1]}")
    monkeypatch.setattr(app_update, "UPDATES_DIR", tmp_path)
    monkeypatch.setattr(app_update, "state", {**app_update.state, "latest": None, "checked": None, "error": None,
                                               "downloaded": None, "downloading": False, "installing": False, "sha256": None})
    yield FakeGitHub
    FakeGitHub.release = None
    srv.shutdown()


def test_no_release_yet_is_not_an_error(github):
    st = app_update.check(force=True)
    assert st["error"] is None and st["latest"] is None and st["update_available"] is False


def test_same_version_is_up_to_date(github):
    github.release = release(__version__)
    assert app_update.check(force=True)["update_available"] is False


def test_newer_release_download_verified(github, tmp_path):
    github.release = release("9.9.9")
    st = app_update.check(force=True)
    assert st["update_available"] and st["latest"] == "9.9.9" and st["sha256"] == hashlib.sha256(INSTALLER).hexdigest()
    assert "Mise à jour" in st["notes"]
    st = app_update.download()
    assert st["error"] is None and st["ready"] and st["progress"] == 100
    assert Path(st["downloaded"]).read_bytes() == INSTALLER


def test_sidecar_sha_when_no_digest(github):
    github.release = release("9.9.9", digest=False)
    assert app_update.check(force=True)["sha256"] == hashlib.sha256(INSTALLER).hexdigest()


def test_tampered_file_is_rejected(github, tmp_path):
    github.release = release("9.9.9", tamper=True, sidecar=False)
    app_update.check(force=True)
    st = app_update.download()
    assert "empreinte" in st["error"] and not st["ready"] and not list(tmp_path.glob("*.exe"))


def test_missing_checksum_is_refused(github):
    github.release = release("9.9.9", digest=False, sidecar=False)
    app_update.check(force=True)
    st = app_update.download()
    assert "SHA-256" in st["error"] and not st["ready"]


def test_install_runs_silent_installer_then_quits(github, monkeypatch):
    github.release = release("9.9.9")
    app_update.check(force=True)
    app_update.download()
    launched, quit_ = [], []
    monkeypatch.setitem(app_update.state, "can_install", True)
    monkeypatch.setattr(app_update.subprocess, "Popen", lambda cmd, **kw: launched.append(cmd))
    st = app_update.install(exit_app=lambda: quit_.append(True))
    assert st["installing"]
    cmd = launched[0]
    assert cmd[0].endswith("Moonjor-Setup-9.9.9.exe") and "/VERYSILENT" in cmd and "/RELAUNCH=1" in cmd and "/CURRENTUSER" in cmd
    import time
    time.sleep(1.3)
    assert quit_ == [True]


def test_install_refused_outside_installed_windows_app(github, monkeypatch):
    github.release = release("9.9.9")
    app_update.check(force=True)
    app_update.download()
    monkeypatch.setitem(app_update.state, "can_install", False)
    st = app_update.install(exit_app=lambda: pytest.fail("must not quit"))
    assert not st["installing"] and "Windows" in st["error"]


def test_api_endpoints(github):
    github.release = release("9.9.9")
    app.testing = True
    c = app.test_client()
    assert c.post("/api/app-update/check", json={}).get_json()["update_available"] is True
    assert c.get("/api/status").get_json()["version"] == __version__
    c.post("/api/app-update/download", json={})
    import time
    for _ in range(50):
        if c.get("/api/app-update").get_json()["ready"]:
            break
        time.sleep(0.1)
    assert c.get("/api/app-update").get_json()["ready"] is True
    assert c.post("/api/app-update/install", json={}).status_code == 400   # not the installed Windows app here


@pytest.mark.network
def test_real_github_api_reachable():
    """The real repository answers (404 until a first release is published)."""
    app_update.check(force=True)
    assert app_update.state["error"] is None
