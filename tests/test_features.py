"""Lyrics, notifications, yt-dlp updater, extension endpoint, local-only API."""
import json
import sys
import time
import zipfile
from pathlib import Path

import pytest

from conftest import register_video, wait_jobs
from moonjor import core, lyrics, notify, updater
from moonjor.server import app

SYNCED = "[00:01.00] One more time\n[00:04.50] We're gonna celebrate\n[00:08.00] Oh yeah, all right"
PLAIN = "One more time\nWe're gonna celebrate\nOh yeah, all right"


@pytest.fixture()
def client():
    app.testing = True
    return app.test_client()


@pytest.fixture()
def fake_lyrics(monkeypatch):
    calls = []

    def fetch(artist, title, album=None, duration=None):
        calls.append((artist, title, album, duration))
        return {"plain": PLAIN, "synced": SYNCED, "instrumental": False}
    monkeypatch.setattr(lyrics, "fetch", fetch)
    return calls


def run(url, **opts):
    job = core.queue.add(url, opts, {})
    wait_jobs([job])
    assert job.status == "done", job.error
    return job, Path(job.filepath)


# ── lyrics ─────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("fmt", ["mp3", "m4a", "flac", "opus"])
def test_lyrics_embedded_and_lrc(media_server, outdir, fake_lyrics, fmt):
    url = register_video(f"lyr{fmt}", media_server, title="Daft Punk - One More Time (Official Video)", duration=320)
    job, f = run(url, format=fmt, lyrics=True)
    assert fake_lyrics[-1][:2] == ("Daft Punk", "One More Time") and fake_lyrics[-1][3] == 320
    assert job.lyrics == "synced"
    stored = lyrics.read(f)
    assert stored["plain"] == PLAIN
    assert f.with_suffix(".lrc").read_text("utf-8").startswith("[ar:Daft Punk]\n[ti:One More Time]\n[00:01.00]")
    assert [t for t, _ in lyrics.parse_lrc(stored["synced"])] == [1.0, 4.5, 8.0]
    # the library never lists .lrc files as tracks
    assert [t["ext"] for t in core.library()] == [fmt]


def test_lyrics_off_and_lrc_off(media_server, outdir, fake_lyrics):
    _, f = run(register_video("lyr-off", media_server), format="mp3", lyrics=False)
    assert not fake_lyrics and lyrics.read(f)["plain"] is None
    core.settings_store.data["lyrics_lrc"] = False
    _, g = run(register_video("lyr-nolrc", media_server, title="A - B"), format="mp3", lyrics=True)
    assert lyrics.read(g)["plain"] == PLAIN and not g.with_suffix(".lrc").exists()


def test_lyrics_trimmed_does_not_send_duration(media_server, outdir, fake_lyrics):
    run(register_video("lyr-trim", media_server, title="A - B"), format="mp3", lyrics=True, start=5, end=10)
    assert fake_lyrics[-1][3] is None


def test_lyrics_failure_never_breaks_download(media_server, outdir, monkeypatch):
    monkeypatch.setattr(lyrics, "fetch", lambda *a, **k: (_ for _ in ()).throw(OSError("offline")))
    job, f = run(register_video("lyr-err", media_server), format="mp3", lyrics=True)
    assert f.exists() and job.lyrics == "none"


def test_wav_gets_no_lyrics(media_server, outdir, fake_lyrics):
    job, _ = run(register_video("lyr-wav", media_server), format="wav", lyrics=True)
    assert job.lyrics is None and not fake_lyrics


def test_lyrics_api(client, media_server, outdir, fake_lyrics):
    _, f = run(register_video("lyr-api", media_server, title="A - B"), format="m4a", lyrics=False)
    d = client.get("/api/lyrics", query_string={"path": str(f)}).get_json()
    assert d["plain"] is None and d["lines"] == []
    d = client.post("/api/lyrics", json={"path": str(f)}).get_json()       # look up on demand
    assert d["plain"] == PLAIN and d["lines"][1] == [4.5, "We're gonna celebrate"]
    assert client.get("/api/lyrics", query_string={"path": "/etc/passwd"}).status_code == 404


@pytest.mark.network
def test_lrclib_real_lookup():
    r = lyrics.fetch("Daft Punk", "One More Time", "Discovery", 320)
    assert r and "celebrate" in r["plain"] and r["synced"].startswith("[")


@pytest.mark.network
def test_lrclib_fuzzy_title_and_unknown():
    r = lyrics.fetch("Daft Punk", "One More Time (Official Video)", None, None)
    assert r and "celebrate" in r["plain"]
    assert lyrics.fetch("Nobody Zzqx", "Song That Does Not Exist 98765", None, 200) is None


# ── notifications ──────────────────────────────────────────────────────────
@pytest.fixture()
def notes(monkeypatch):
    core.settings_store.data["notifications"] = True
    core.queue.ui_state(False)
    notify.sent.clear()
    monkeypatch.setattr(notify, "_show", lambda *a: None)   # don't pop real notifications during tests
    return notify.sent


def test_notification_single_with_cover(media_server, outdir, notes):
    run(register_video("n1", media_server), format="mp3")
    time.sleep(2)
    assert len(notes) == 1
    n = notes[0]
    assert n["title"] == "Téléchargement terminé" and n["body"] == "One More Time · Daft Test"
    assert n["image"] and Path(n["image"]).read_bytes()[:2] == b"\xff\xd8" and n["folder"] == str(outdir)


def test_notifications_are_batched(media_server, outdir, notes):
    jobs = [core.queue.add(register_video(f"nb{i}", media_server, title=f"Artist - Song {i}"), {"format": "mp3"}, {}) for i in range(3)]
    wait_jobs(jobs)
    time.sleep(2)
    assert [n["title"] for n in notes] == ["3 titres téléchargés"]


def test_no_notification_when_window_focused_or_disabled(media_server, outdir, notes):
    core.queue.ui_state(True)
    run(register_video("nf", media_server), format="mp3")
    core.queue.ui_state(False)
    core.settings_store.data["notifications"] = False
    run(register_video("nd", media_server, title="X - Y"), format="mp3")
    time.sleep(2)
    assert notes == []


def test_error_notification(media_server, outdir, notes):
    job = core.queue.add("moonjor-test:nope-missing", {"format": "mp3"}, {"title": "Titre cassé"})
    wait_jobs([job])
    time.sleep(2)
    assert notes[-1]["title"] == "Échec du téléchargement" and "indisponible" in notes[-1]["body"]


def test_ui_state_endpoint(client):
    client.post("/api/ui-state", json={"focused": True})
    assert core.queue.ui_focused is True
    client.post("/api/ui-state", json={"focused": False})
    assert core.queue.ui_focused is False


# ── yt-dlp updater ─────────────────────────────────────────────────────────
def test_version_compare():
    assert updater.vtuple("2026.11.23") > updater.vtuple("2026.9.30")
    assert updater.vtuple("2026.11.23.1") > updater.vtuple("2026.11.23")


@pytest.mark.network
def test_update_check_real_pypi(client):
    st = client.post("/api/update/check", json={}).get_json()
    assert st["latest"] and st["current"] and st["error"] is None
    assert st["update_available"] == (updater.vtuple(st["latest"]) > updater.vtuple(st["current"]))


@pytest.mark.network
def test_frozen_update_downloads_wheels_and_loads_them(tmp_path, monkeypatch):
    """Installed-app mode: wheels from PyPI are verified, stored, and importable."""
    monkeypatch.setattr(updater, "UPDATES_DIR", tmp_path)
    monkeypatch.setattr(updater, "MANIFEST", tmp_path / "active.json")
    monkeypatch.setattr(updater, "FROZEN", True)
    monkeypatch.setitem(updater.state, "installed", None)
    st = updater.install()
    assert st["error"] is None, st["error"]
    man = json.loads((tmp_path / "active.json").read_text())
    assert man["version"] == st["installed"] and len(man["wheels"]) == 2
    with zipfile.ZipFile(man["wheels"][0]) as z:
        assert "yt_dlp/version.py" in z.namelist()
    # A fresh interpreter importing yt_dlp from the downloaded wheel only
    import subprocess
    code = f"import sys; sys.path.insert(0, {man['wheels'][0]!r}); import yt_dlp; print(yt_dlp.__file__, yt_dlp.version.__version__)"
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, check=True).stdout
    assert man["wheels"][0] in out and man["version"] in out
    # apply_downloaded_update puts it on sys.path when the bundled version is older
    monkeypatch.setattr(updater, "_bundled_version", lambda: "2000.1.1")
    before = list(sys.path)
    updater.apply_downloaded_update()
    assert set(sys.path[:2]) == set(man["wheels"])
    sys.path[:] = before
    # ... and ignores it when the app itself ships something newer
    monkeypatch.setattr(updater, "_bundled_version", lambda: "2999.1.1")
    updater.apply_downloaded_update()
    assert sys.path == before


def test_install_failure_is_reported(monkeypatch):
    monkeypatch.setattr(updater, "FROZEN", True)
    monkeypatch.setattr(updater, "_install_wheels", lambda: (_ for _ in ()).throw(OSError("réseau coupé")))
    st = updater.install()
    assert "réseau coupé" in st["error"] and not st["installing"]


# ── extension endpoint & local-only API ────────────────────────────────────
def test_enqueue_url_single_and_playlist(client, media_server, outdir, monkeypatch):
    url = register_video("ext1", media_server)
    r = client.post("/api/enqueue-url", json={"url": "https://www.youtube.com/watch?v=x", "options": {"format": "m4a"},
                                              "meta": {"title": "Depuis Chrome"}}).get_json()
    assert r["count"] == 1 and core.queue.jobs[r["jobs"][0]].title == "Depuis Chrome"
    core.queue.cancel(r["jobs"][0])

    entries = [{"url": url, "title": "a"}, {"url": url, "title": "b"}]
    monkeypatch.setattr(core, "get_info", lambda u: {"type": "playlist", "title": "Ma Playlist", "entries": entries})
    r = client.post("/api/enqueue-url", json={"url": "https://www.youtube.com/watch?v=x&list=PL123",
                                              "options": {"format": "mp3", "whole_playlist": True}}).get_json()
    assert r["count"] == 2 and r["playlist"] == "Ma Playlist"
    jobs = [core.queue.jobs[i] for i in r["jobs"]]
    assert all(j.opts["playlist_title"] == "Ma Playlist" and "whole_playlist" not in j.opts for j in jobs)
    wait_jobs(jobs)
    assert all(j.status == "done" for j in jobs)
    assert client.post("/api/enqueue-url", json={"url": "javascript:alert(1)"}).status_code == 400


def test_rejects_foreign_host_header(client):
    assert client.get("/api/status", headers={"Host": "evil.example:8765"}).status_code == 403
    assert client.get("/api/status", headers={"Host": "127.0.0.1:8765"}).status_code == 200
    assert client.get("/api/status", headers={"Host": "localhost"}).status_code == 200


def test_rejects_non_json_posts(client):
    """A web page can't drive the API with a 'simple' (no-preflight) cross-site form post."""
    r = client.post("/api/download", data='{"items":[{"url":"x"}]}', content_type="text/plain")
    assert r.status_code == 415


def test_extension_endpoint(client):
    d = client.get("/api/extension").get_json()
    assert d["path"].endswith("extension")


def test_mix_playlist_uses_watch_url(client, outdir, monkeypatch):
    seen = []
    monkeypatch.setattr(core, "get_info", lambda u: seen.append(u) or {"title": "Mix", "entries": []})
    mix = "https://www.youtube.com/watch?v=8LRg0PsPHxo&list=RD8LRg0PsPHxo&start_radio=1"
    client.post("/api/enqueue-url", json={"url": mix, "options": {"whole_playlist": True}})
    client.post("/api/enqueue-url", json={"url": "https://www.youtube.com/playlist?list=PLabc"})
    assert seen == [mix, "https://www.youtube.com/playlist?list=PLabc"]


def test_extension_hello_and_guide(client):
    from moonjor import server
    server.EXT_STATE.update(seen=0.0, version=None, guide=False)
    assert client.get("/api/extension").get_json()["connected"] is False
    client.post("/api/extension/hello", json={"version": "1.2.0"})
    d = client.get("/api/extension").get_json()
    assert d["connected"] is True and d["version"] == "1.2.0" and d["show_guide"] is False
    client.post("/api/extension/guide", json={})
    assert client.get("/api/extension").get_json()["show_guide"] is True
    assert client.get("/api/extension").get_json()["show_guide"] is False   # shown once


# ── bug report & log ───────────────────────────────────────────────────────
def test_report_contains_environment_and_error_without_personal_paths(client, outdir, monkeypatch):
    from moonjor import diagnostics
    diagnostics.recent_errors.clear()
    home = str(Path.home())
    job = core.queue.add("moonjor-test:report-missing", {"format": "mp3"}, {})
    wait_jobs([job])
    diagnostics.record_error("Test", f"échec dans {home}/Music/x.mp3", "https://youtu.be/abc", f"Traceback {home}/secret")
    r = client.post("/api/report", json={"description": "La pochette manque", "job_id": job.id}).get_json()
    assert r["title"] == "Problème : La pochette manque"
    assert "Moonjor :" in r["body"] and "yt-dlp :" in r["body"] and "Vidéo indisponible" in r["body"]
    assert r["url"].startswith("https://github.com/moonjor97/Moonjor/issues/new?title=")
    general = client.post("/api/report", json={}).get_json()["body"]
    assert home not in general and "~/Music/x.mp3" in general


def test_internal_errors_are_logged_and_readable(client, monkeypatch):
    from moonjor import diagnostics
    monkeypatch.setattr(core, "library", lambda: 1 / 0)
    app.config["PROPAGATE_EXCEPTIONS"] = False
    r = client.get("/api/library")
    assert r.status_code == 500 and "ZeroDivisionError" in r.get_json()["error"]
    assert diagnostics.recent_errors[0]["kind"] == "Erreur interne"
    assert client.get("/api/nope").status_code == 404   # HTTP errors are untouched


def test_anonymize_username(monkeypatch):
    from moonjor import diagnostics
    monkeypatch.setenv("USERNAME", "Jeanne")
    assert diagnostics.anonymize(r"C:\Users\Jeanne\Music\a.mp3") == r"C:\Users\<utilisateur>\Music\a.mp3"
