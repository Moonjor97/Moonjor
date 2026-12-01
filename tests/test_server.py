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
    client.delete("/api/history")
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
    client.post(f"/api/jobs/{jid}/cancel")
    wait_jobs([job])
    assert job.status == "cancelled"
    core.settings_store.data["rate_limit"] = ""
    client.post(f"/api/jobs/{jid}/retry")
    time.sleep(0.2)
    wait_jobs([job])
    assert job.status == "done"
    client.post("/api/jobs/clear")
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
