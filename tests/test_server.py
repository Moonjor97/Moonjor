"""HTTP API tests (Flask test client) + real YouTube calls (marked network)."""
import json
import time
from pathlib import Path

import pytest

from conftest import register_video, wait_jobs
from moonjor import core
from moonjor.server import app


@pytest.fixture()
def client():
    app.testing = True
    return app.test_client()


def test_index_and_static(client):
    r = client.get("/")
    assert r.status_code == 200 and b"Moonjor" in r.data
    for f in ("app.js", "app.css"):
        assert client.get(f"/static/{f}").status_code == 200
    assert client.get("/static/../core.py").status_code == 404


def test_status(client, outdir):
    d = client.get("/api/status").get_json()
    assert d["ffmpeg"] is True and d["ytdlp"] and d["settings"]["output_dir"] == str(outdir)
    assert "js_runtime" in d


def test_settings_api(client, outdir):
    d = client.post("/api/settings", json={"format": "opus", "accent": "mint", "nope": 1}).get_json()
    assert d["format"] == "opus" and d["accent"] == "mint" and "nope" not in d
    assert client.get("/api/settings").get_json()["accent"] == "mint"
    assert json.loads(core.SETTINGS_FILE.read_text())["accent"] == "mint"   # persisted on disk


def test_bad_requests(client):
    assert client.post("/api/info", json={}).status_code == 400
    assert client.post("/api/download", json={"items": []}).status_code == 400
    assert client.get("/api/search?q=").get_json() == []


def test_info_error_is_friendly(client):
    r = client.post("/api/info", json={"url": "moonjor-test:missing"})
    assert r.status_code == 502 and "indisponible" in r.get_json()["error"]


def test_full_download_flow(client, media_server, outdir):
    url = register_video("api1", media_server)
    r = client.post("/api/download", json={
        "items": [{"url": url, "title": "One More Time", "thumbnail": "x.jpg",
                   "options": {"tags": {"album": "Discovery"}}}],
        "options": {"format": "mp3", "quality": "256"}})
    jid = r.get_json()["jobs"][0]
    wait_jobs([core.queue.jobs[jid]])
    jobs = client.get("/api/jobs").get_json()
    job = next(j for j in jobs if j["id"] == jid)
    assert job["status"] == "done" and job["format"] == "mp3" and job["quality"] == "256"
    path = job["filepath"]

    hist = client.get("/api/history").get_json()
    assert hist[0]["filepath"] == path

    lib = client.get("/api/library").get_json()
    assert [t["path"] for t in lib] == [path]

    # streaming with range requests (needed for seeking in the player)
    r = client.get("/api/file", query_string={"path": path}, headers={"Range": "bytes=0-99"})
    assert r.status_code == 206 and len(r.data) == 100
    r = client.get("/api/file", query_string={"path": path, "dl": "1"})
    assert "attachment" in r.headers["Content-Disposition"]

    r = client.get("/api/cover", query_string={"path": path})
    assert r.status_code == 200 and r.data[:2] == b"\xff\xd8"          # JPEG

    # delete
    assert client.delete("/api/file", json={"path": path}).status_code == 200
    assert not Path(path).exists()
    assert client.get("/api/library").get_json() == []

    # clear history
    client.delete("/api/history", json={})
    assert client.get("/api/history").get_json() == []


def test_file_endpoints_reject_outside_paths(client, outdir, tmp_path):
    secret = tmp_path / "secret.mp3"
    secret.write_bytes(b"x")
    for p in (str(secret), "/etc/passwd", str(outdir / ".." / "secret.mp3")):
        assert client.get("/api/file", query_string={"path": p}).status_code == 404
        assert client.get("/api/cover", query_string={"path": p}).status_code == 404
        assert client.delete("/api/file", json={"path": p}).status_code == 404
    assert secret.exists()


def test_cancel_retry_clear(client, media_server, outdir):
    core.settings_store.data["rate_limit"] = "40K"
    url = register_video("api-cancel", media_server)
    jid = client.post("/api/download", json={"items": [{"url": url}], "options": {"format": "mp3"}}).get_json()["jobs"][0]
    job = core.queue.jobs[jid]
    while job.status != "downloading":
        time.sleep(0.05)
    client.post(f"/api/jobs/{jid}/cancel", json={})
    wait_jobs([job])
    assert job.status == "cancelled"
    core.settings_store.data["rate_limit"] = ""
    client.post(f"/api/jobs/{jid}/retry", json={})
    time.sleep(0.2)
    wait_jobs([job])
    assert job.status == "done"
    client.post("/api/jobs/clear", json={})
    assert client.get("/api/jobs").get_json() == []


def test_sse_stream(client, outdir):
    r = client.get("/api/events", buffered=False)
    first = next(r.response).decode()
    assert first.startswith("data: ") and isinstance(json.loads(first[6:]), list)
    r.close()


# ── real YouTube (needs network access to youtube.com) ─────────────────────
@pytest.mark.network
def test_real_youtube_search(client):
    res = client.get("/api/search", query_string={"q": "daft punk one more time", "limit": 5}).get_json()
    assert len(res) == 5
    top = res[0]
    assert len(top["id"]) == 11 and top["url"].startswith("https://www.youtube.com/watch?v=")
    assert top["duration"] and top["thumbnail"].startswith("https://i.ytimg.com/")
    assert any("Daft Punk" in r["title"] for r in res)


@pytest.mark.network
def test_real_youtube_playlist(client):
    url = "https://www.youtube.com/playlist?list=PLFgquLnL59alCl_2TQvOiD5Vgm1hCaGSI"
    d = client.post("/api/info", json={"url": url}).get_json()
    assert d["type"] == "playlist" and d["count"] > 20 and d["title"]
    assert all(e["url"].startswith("https://www.youtube.com/watch?v=") for e in d["entries"][:10])


# ── audit fixes ────────────────────────────────────────────────────────────
@pytest.mark.parametrize("path", ["/api/restart", "/api/jobs/clear", "/api/update/install", "/api/pick-folder", "/api/extension/browser"])
def test_cross_site_simple_posts_are_refused(client, path):
    """A web page can send a body-less or form POST without CORS pre-flight: it must be refused."""
    assert client.post(path).status_code == 415
    assert client.post(path, data="a=1", content_type="application/x-www-form-urlencoded").status_code == 415


def test_foreign_origin_is_refused(client):
    assert client.post("/api/jobs/clear", json={}, headers={"Origin": "https://evil.example"}).status_code == 403
    assert client.get("/api/history", headers={"Origin": "https://evil.example"}).status_code == 403
    assert client.post("/api/jobs/clear", json={}, headers={"Origin": "http://127.0.0.1:8765"}).status_code == 200
    assert client.post("/api/jobs/clear", json={}, headers={"Origin": "chrome-extension://abcdef"}).status_code == 200


@pytest.mark.parametrize("patch,msg", [
    ({"output_dir": ""}, "vide"), ({"output_dir": "relatif/dossier"}, "chemin complet"),
    ({"filename_template": "../../Windows/x"}, "sortir"), ({"rate_limit": "vite"}, "débit"),
    ({"cookies_browser": "netscape"}, "Navigateur"), ({"concurrency": "beaucoup"}, ""), ({"format": "exe"}, "Format"),
])
def test_invalid_settings_rejected_and_unchanged(client, outdir, patch, msg):
    before = client.get("/api/settings").get_json()
    r = client.post("/api/settings", json=patch)
    assert r.status_code == 400 and msg in r.get_json()["error"]
    assert client.get("/api/settings").get_json() == before


def test_settings_types_are_coerced(client, outdir):
    d = client.post("/api/settings", json={"concurrency": "99", "normalize": "true", "cookies_browser": "Firefox"}).get_json()
    assert d["concurrency"] == 8 and d["normalize"] is True and d["cookies_browser"] == "firefox"


def test_delete_removes_lrc_and_history_flags_missing(client, media_server, outdir):
    url = register_video("audit-del", media_server)
    jid = client.post("/api/download", json={"items": [{"url": url}], "options": {"format": "mp3"}}).get_json()["jobs"][0]
    wait_jobs([core.queue.jobs[jid]])
    f = Path(core.queue.jobs[jid].filepath)
    f.with_suffix(".lrc").write_text("[00:01.00] x")
    assert client.get("/api/history").get_json()[0]["exists"] is True
    assert client.delete("/api/file", json={"path": str(f)}).status_code == 200
    assert not f.exists() and not f.with_suffix(".lrc").exists()
    assert client.get("/api/history").get_json()[0]["exists"] is False


def test_bad_download_items_ignored(client):
    assert client.post("/api/download", json={"items": ["x", {"url": 3}, {}]}).status_code == 400
    assert client.get("/api/search", query_string={"q": "", "limit": "zz"}).status_code == 200


def test_corrupted_json_store_recovers(tmp_path):
    bad = tmp_path / "history.json"
    bad.write_text("{ pas du json")
    store = core.JsonStore(bad, [])
    assert store.data == [] and (tmp_path / "history.corrupt.json").exists()
    wrong_type = tmp_path / "settings.json"
    wrong_type.write_text("[1, 2]")
    assert core.JsonStore(wrong_type, {}).data == {}


def test_library_skips_hidden_and_temp_folders(outdir):
    (outdir / ".moonjor-tmp" / "x").mkdir(parents=True)
    (outdir / ".moonjor-tmp" / "x" / "partial.mp3").write_bytes(b"x")
    (outdir / "$RECYCLE.BIN").mkdir()
    (outdir / "$RECYCLE.BIN" / "old.mp3").write_bytes(b"x")
    (outdir / "Album").mkdir()
    (outdir / "Album" / "ok.mp3").write_bytes(b"x")
    assert [t["rel"].replace("\\", "/") for t in core.library()] == ["Album/ok.mp3"]
