"""Smoke-test a built Moonjor executable (frozen app): start it, download & convert a file, check everything.

    python packaging/smoke_test.py dist/Moonjor/Moonjor(.exe) [--youtube]

Uses only the tools bundled with the app (bin/ffmpeg). --youtube additionally tries a real YouTube
download and reports the result without failing (CI machines are often blocked by YouTube)."""
import functools
import http.server
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path



for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def api(port, path, body=None, timeout=30):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", method="POST" if body is not None else "GET",
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"} if body is not None else {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        return json.loads(raw) if r.headers.get_content_type() == "application/json" else raw


def check(cond, msg):
    print(("  ✔ " if cond else "  ✘ ") + msg, flush=True)
    if not cond:
        raise SystemExit(1)


def wait_job(port, job_id, timeout=240):
    end = time.time() + timeout
    while time.time() < end:
        job = next(j for j in api(port, "/api/jobs") if j["id"] == job_id)
        if job["status"] in ("done", "error", "cancelled"):
            return job
        time.sleep(1)
    raise TimeoutError(job_id)


def main():
    exe = Path(sys.argv[1]).resolve()
    youtube = "--youtube" in sys.argv
    home = Path(tempfile.mkdtemp(prefix="moonjor-smoke-home-"))
    out = Path(tempfile.mkdtemp(prefix="moonjor-smoke-out-"))
    media = Path(tempfile.mkdtemp(prefix="moonjor-smoke-media-"))
    port = free_port()
    print(f"Moonjor smoke test: {exe}", flush=True)

    bundled = exe.parent / "bin"
    ffmpeg = shutil.which("ffmpeg", path=str(bundled)) or shutil.which("ffmpeg")
    check(bool(ffmpeg), f"ffmpeg available for the test ({ffmpeg})")
    subprocess.run([ffmpeg, "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=12",
                    "-f", "lavfi", "-i", "testsrc=size=640x360:rate=25:duration=12", "-shortest",
                    "-c:v", "mpeg4", "-c:a", "aac", str(media / "Smoke Artist - Smoke Song.mp4")], check=True)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(media))
    handler.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    env = {**os.environ, "MOONJOR_HOME": str(home)}
    proc = subprocess.Popen([str(exe), "--headless", "--port", str(port)], env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        st = None
        for _ in range(120):
            try:
                st = api(port, "/api/status", timeout=2)
                break
            except Exception:
                if proc.poll() is not None:
                    log = home / "moonjor.log"
                    print(log.read_text(errors="replace") if log.exists() else "(no log)")
                    check(False, f"app exited early with code {proc.returncode}")
                time.sleep(0.5)
        check(st is not None, "app answers on /api/status")
        check(st["frozen"] is True, "running as the packaged app")
        check(st["ffmpeg"] is True, "FFmpeg found (bundled)")
        check(bool(st["js_runtime"]), f"JavaScript runtime found ({st['js_runtime']})")
        print(f"  · yt-dlp {st['ytdlp']}", flush=True)
        check(b"Moonjor" in api(port, "/"), "UI page served")
        check(len(api(port, "/static/app.js")) > 10000, "UI script served")

        api(port, "/api/settings", {"output_dir": str(out), "sponsorblock": False, "lyrics": False,
                                    "notifications": False, "auto_update": False})
        url = f"http://127.0.0.1:{srv.server_address[1]}/" + urllib.parse.quote("Smoke Artist - Smoke Song.mp4")
        jid = api(port, "/api/download", {"items": [{"url": url, "title": "Smoke Song"}],
                                          "options": {"format": "mp3", "quality": "192"}})["jobs"][0]
        job = wait_job(port, jid)
        check(job["status"] == "done", f"download + MP3 conversion ({job['error'] or 'ok'})")
        f = Path(job["filepath"])
        check(f.exists() and f.suffix == ".mp3" and f.stat().st_size > 50_000, f"file written: {f.name}")
        lib = api(port, "/api/library")
        check(len(lib) == 1 and lib[0]["path"] == str(f), "library lists the file")
        check(len(api(port, "/api/file?path=" + urllib.parse.quote(str(f)))) == f.stat().st_size, "file streams to the player")

        jid = api(port, "/api/download", {"items": [{"url": url}], "options": {"format": "flac"}})["jobs"][0]
        check(wait_job(port, jid)["status"] == "done", "FLAC conversion")

        if sys.platform == "win32":
            import winreg
            run_key = r"Software\Microsoft\Windows\CurrentVersion\Run"
            d = api(port, "/api/settings", {"autostart": True})
            check(d["autostart"] is True, "« Démarrer avec Windows » activé depuis l'app")
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, run_key) as k:
                val = winreg.QueryValueEx(k, "Moonjor")[0]
            check(str(exe).lower() in val.lower() and val.endswith("--minimized"), f"entrée de démarrage écrite ({val})")
            check(api(port, "/api/status")["desktop"]["autostart"] is True, "l'app relit l'état du registre")
            api(port, "/api/settings", {"autostart": False})
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, run_key) as k:
                    winreg.QueryValueEx(k, "Moonjor")
                gone = False
            except OSError:
                gone = True
            check(gone, "entrée de démarrage retirée")

            # Start like Windows does at logon: hidden window + tray icon, then quit cleanly
            port2 = free_port()
            mini = subprocess.Popen([str(exe), "--minimized", "--port", str(port2)],
                                    env={**env, "MOONJOR_HOME": str(home) + "-mini"})
            st2 = None
            for _ in range(120):
                try:
                    st2 = api(port2, "/api/status", timeout=2)
                    break
                except Exception:
                    time.sleep(0.5)
            check(st2 is not None, "démarrage discret (--minimized)")
            for _ in range(20):
                if api(port2, "/api/status")["desktop"]["tray"]:
                    break
                time.sleep(0.5)
            dk = api(port2, "/api/status")["desktop"]
            check(dk["tray"] is True, f"icône dans la zone de notification ({dk.get('tray_error') or 'ok'})")
            check(api(port2, "/api/window/show", {}).get("shown") is True, "la fenêtre se rouvre à la demande")
            api(port2, "/api/app/quit", {})
            try:
                mini.wait(20)
                quit_ok = True
            except subprocess.TimeoutExpired:
                mini.kill()
                quit_ok = False
            check(quit_ok, "« Quitter » ferme complètement Moonjor")

        upd = api(port, "/api/update")
        check("current" in upd, f"updater reachable (mode {upd.get('mode')})")
        ext = api(port, "/api/extension")
        print(f"  · extension folder: {ext['path']} (present: {ext['exists']})", flush=True)

        if youtube:
            api(port, "/api/settings", {"sponsorblock": True, "lyrics": True})
            jid = api(port, "/api/download", {"items": [{"url": "https://www.youtube.com/watch?v=jNQXAC9IVRw"}],
                                              "options": {"format": "mp3"}})["jobs"][0]
            job = wait_job(port, jid, 300)
            print(f"  · real YouTube download: {job['status']} {job['error'] or job['filepath']} (lyrics: {job.get('lyrics')})", flush=True)
        print("SMOKE TEST PASSED", flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.kill()
        srv.shutdown()


if __name__ == "__main__":
    main()
