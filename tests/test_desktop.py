"""Tray/autostart integration and the launcher's single-instance behaviour."""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

from conftest import register_video, wait_jobs  # noqa: F401
from moonjor import core, desktop
from moonjor.server import app

ROOT = Path(__file__).resolve().parents[1]


class FakeWinreg:
    """Just enough of winreg for HKCU\\...\\Run."""
    HKEY_CURRENT_USER, KEY_SET_VALUE, REG_SZ = "HKCU", 2, 1

    def __init__(self):
        self.values = {}

    class _Key:
        def __init__(self, reg, path):
            self.reg, self.path = reg, path

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def CreateKeyEx(self, root, path, reserved, access):
        return self._Key(self, path)

    def OpenKey(self, root, path):
        return self._Key(self, path)

    def SetValueEx(self, key, name, reserved, kind, value):
        self.values[(key.path, name)] = value

    def QueryValueEx(self, key, name):
        if (key.path, name) not in self.values:
            raise FileNotFoundError(name)
        return self.values[(key.path, name)], 1

    def DeleteValue(self, key, name):
        if (key.path, name) not in self.values:
            raise FileNotFoundError(name)
        del self.values[(key.path, name)]


@pytest.fixture()
def fake_windows(monkeypatch):
    reg = FakeWinreg()
    monkeypatch.setattr(desktop, "winreg", reg)
    monkeypatch.setattr(desktop, "WINDOWS", True)
    monkeypatch.setattr(desktop, "FROZEN", True)
    return reg


@pytest.fixture()
def client():
    app.testing = True
    return app.test_client()


def test_autostart_via_settings(client, outdir, fake_windows):
    st = client.get("/api/status").get_json()["desktop"]
    assert st["autostart_supported"] is True and st["autostart"] is False
    d = client.post("/api/settings", json={"autostart": True}).get_json()
    assert d["autostart"] is True
    assert fake_windows.values[(desktop.RUN_KEY, "Moonjor")] == f'"{sys.executable}" --minimized'
    assert client.get("/api/status").get_json()["desktop"]["autostart"] is True
    d = client.post("/api/settings", json={"autostart": "false"}).get_json()
    assert d["autostart"] is False and not fake_windows.values
    client.post("/api/settings", json={"autostart": False})   # removing twice is fine


def test_autostart_refused_outside_installed_app(client, outdir):
    assert desktop.autostart_supported() is False   # source checkout on Linux
    r = client.post("/api/settings", json={"autostart": True})
    assert r.status_code == 400 and "Windows" in r.get_json()["error"]
    assert client.post("/api/settings", json={"autostart": False}).status_code == 200


def test_window_show_endpoint(client):
    calls = []
    desktop.hooks["show"] = None
    assert client.post("/api/window/show", json={}).get_json() == {"shown": False}
    desktop.hooks["show"] = lambda: calls.append(1)
    assert client.post("/api/window/show", json={}).get_json() == {"shown": True} and calls == [1]
    desktop.hooks["show"] = None


def test_tray_menu():
    spec = desktop.menu_spec(lambda: 1, lambda: 2, lambda: 3)
    labels = [e[0] if e else None for e in spec]
    assert labels == ["Ouvrir Moonjor", "Ouvrir le dossier de musique", None, "Quitter Moonjor"]
    assert spec[0][2] is True   # double-click opens the window


def test_tray_unavailable_is_not_an_error():
    assert desktop.start_tray(lambda: 0, lambda: 0, lambda: 0) in (True, False)
    desktop.stop_tray()


# ── launcher: single instance + moonjor:// links ───────────────────────────
def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def api(port, path, body=None):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"} if body is not None else {},
                                 method="POST" if body is not None else "GET")
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.loads(r.read())


def test_second_launch_hands_link_to_running_instance(tmp_path):
    port = free_port()
    env = {**os.environ, "MOONJOR_HOME": str(tmp_path / "home")}
    first = subprocess.Popen([sys.executable, "run.py", "--headless", "--port", str(port)], cwd=ROOT, env=env,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                api(port, "/api/status")
                break
            except Exception:
                time.sleep(0.1)
        api(port, "/api/settings", {"output_dir": str(tmp_path / "Music"), "notifications": False})
        link = "moonjor://download?url=" + urllib.parse.quote("https://www.youtube.com/watch?v=dQw4w9WgXcQ", safe="")
        t0 = time.time()
        second = subprocess.run([sys.executable, "run.py", "--headless", "--port", str(port), link], cwd=ROOT, env=env,
                                capture_output=True, timeout=60)
        assert second.returncode == 0 and time.time() - t0 < 30, second.stderr[-500:]
        jobs = api(port, "/api/jobs")
        assert [j["url"] for j in jobs] == ["https://www.youtube.com/watch?v=dQw4w9WgXcQ"]
        assert first.poll() is None, "the first instance keeps running"
    finally:
        first.terminate()
        first.wait(10)


def test_tray_builds_real_pystray_menu(monkeypatch):
    """Regression: pystray rejected our menu callbacks (ValueError) so the tray icon never appeared."""
    monkeypatch.setenv("PYSTRAY_BACKEND", "dummy")   # before the first import: no display needed
    pystray = pytest.importorskip("pystray")
    import importlib
    importlib.reload(pystray)
    calls = []
    monkeypatch.setattr(desktop.threading, "Thread", lambda target, **kw: type("T", (), {"start": lambda self: None})())
    assert desktop.start_tray(lambda: calls.append("open"), lambda: calls.append("music"), lambda: calls.append("quit")) is True, desktop.tray_state["error"]
    icon = desktop.tray_state["icon"]
    items = [i for i in icon.menu.items if i is not pystray.Menu.SEPARATOR]
    assert [i.text for i in items] == ["Ouvrir Moonjor", "Ouvrir le dossier de musique", "Quitter Moonjor"]
    for i in items:
        i(icon)
    assert calls == ["open", "music", "quit"]
    desktop.tray_state.update(running=False, icon=None)
