"""Windows only: install Moonjor-Setup silently, verify it end to end, then uninstall.

    python packaging/installer_test.py dist/Moonjor-Setup-1.1.0.exe
"""
import functools
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
import winreg
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = Path(os.environ["LOCALAPPDATA"]) / "Programs" / "Moonjor"
EXE = APP / "Moonjor.exe"
START_MENU = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Moonjor.lnk"



for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

def check(cond, msg):
    print(("  ✔ " if cond else "  ✘ ") + msg, flush=True)
    if not cond:
        raise SystemExit(1)


def reg_value(path):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as k:
            return winreg.QueryValueEx(k, "")[0]
    except OSError:
        return None


def jobs(port):
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/jobs", timeout=5) as r:
        return json.loads(r.read())


def wait_status(port, seconds=60):
    for _ in range(seconds * 2):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status", timeout=2) as r:
                return json.loads(r.read())
        except Exception:
            time.sleep(0.5)
    return None


def main():
    setup = Path(sys.argv[1]).resolve()
    print(f"Installer test: {setup.name} ({setup.stat().st_size / 1e6:.0f} MB)", flush=True)
    log = Path(tempfile.gettempdir()) / "moonjor-setup.log"
    r = subprocess.run([str(setup), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CURRENTUSER",
                        "/TASKS=desktopicon", f"/LOG={log}"], timeout=600)
    check(r.returncode == 0, f"silent install (exit {r.returncode})")
    check(EXE.exists(), f"installed to {APP}")
    for f in ("bin/ffmpeg.exe", "bin/ffprobe.exe", "bin/deno.exe", "chrome-extension/manifest.json", "unins000.exe"):
        check((APP / f).exists(), f"{f} present")
    check(START_MENU.exists(), "Start-menu shortcut")
    cmd = reg_value(r"Software\Classes\moonjor\shell\open\command")
    check(cmd is not None and str(EXE) in cmd, f"moonjor:// protocol registered ({cmd})")

    # Full functional test of the installed app
    r = subprocess.run([sys.executable, str(HERE / "smoke_test.py"), str(EXE)] + sys.argv[2:], timeout=900)
    check(r.returncode == 0, "smoke test of the installed app")

    # moonjor:// link → Windows starts Moonjor (via the registry) which queues the URL in the running instance
    home = tempfile.mkdtemp(prefix="moonjor-proto-")
    media = Path(tempfile.mkdtemp(prefix="moonjor-proto-media-"))
    subprocess.run([str(APP / "bin" / "ffmpeg.exe"), "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                    "sine=duration=5", str(media / "Proto Artist - Proto Song.m4a")], check=True)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(media)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    media_url = f"http://127.0.0.1:{srv.server_address[1]}/" + urllib.parse.quote("Proto Artist - Proto Song.m4a")
    env = {**os.environ, "MOONJOR_HOME": home}
    app = subprocess.Popen([str(EXE), "--headless", "--port", "8765"], env=env)
    try:
        check(wait_status(8765) is not None, "installed app running on the default port")
        urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8765/api/settings", method="POST",
                               data=json.dumps({"output_dir": str(Path(home) / "Music"), "lyrics": False,
                                                "sponsorblock": False, "notifications": False}).encode(),
                               headers={"Content-Type": "application/json"}), timeout=5)
        os.startfile("moonjor://download?url=" + urllib.parse.quote(media_url, safe=""))   # like the extension does
        ok = False
        for _ in range(120):
            js = [j for j in jobs(8765) if j["url"] == media_url]
            if js and js[0]["status"] == "done":
                ok = True
                break
            time.sleep(0.5)
        check(ok, "moonjor:// link handed to the running instance and downloaded")
    finally:
        app.terminate()
        app.wait(15)
        srv.shutdown()

    # A Moonjor left running in the notification area must not block a manual reinstall (files in use)
    app = subprocess.Popen([str(EXE), "--headless", "--port", "8765"], env=env)
    check(wait_status(8765) is not None, "Moonjor running before the reinstall")
    r = subprocess.run([str(setup), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CURRENTUSER", f"/LOG={log}"], timeout=600)
    check(r.returncode == 0, f"install over a running Moonjor (exit {r.returncode})")
    check(app.poll() is not None, "the installer stopped the running Moonjor first")
    time.sleep(2)

    # Self-update path: silent install over the existing one with /RELAUNCH=1 must restart Moonjor
    r = subprocess.run([str(setup), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CURRENTUSER",
                        "/CLOSEAPPLICATIONS", "/RELAUNCH=1"], timeout=600)
    check(r.returncode == 0, "silent update over the installed version")
    st = wait_status(8765, 60)
    check(st is not None and st.get("frozen"), "installer relaunched Moonjor after the update")
    subprocess.run(["taskkill", "/IM", "Moonjor.exe", "/F"], capture_output=True)
    time.sleep(2)

    # The app may have added itself to the startup programs: the uninstaller must remove it
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, "Moonjor", 0, winreg.REG_SZ, f'"{EXE}" --minimized')

    r = subprocess.run([str(APP / "unins000.exe"), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], timeout=300)
    for _ in range(60):  # the uninstaller finishes in a child process
        if not EXE.exists():
            break
        time.sleep(1)
    check(not EXE.exists(), "uninstalled")
    check(reg_value(r"Software\Classes\moonjor") is None, "moonjor:// protocol removed")
    startup_left = True
    for _ in range(30):   # the uninstaller may still be finishing in its child process
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as k:
                winreg.QueryValueEx(k, "Moonjor")
            time.sleep(1)
        except OSError:
            startup_left = False
            break
    check(not startup_left, "startup entry removed by the uninstaller")
    print("INSTALLER TEST PASSED", flush=True)


if __name__ == "__main__":
    main()
