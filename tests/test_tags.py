"""Tag editor: read/write tags and covers on real files produced by the pipeline."""
import base64
import os
import subprocess
import tempfile
from pathlib import Path

import pytest

from conftest import probe, register_video, wait_jobs
from moonjor import core, tags
from moonjor.server import app


@pytest.fixture()
def client():
    app.testing = True
    return app.test_client()


def download(media_server, vid, fmt, **extra):
    job = core.queue.add(register_video(vid, media_server, **extra), {"format": fmt}, {})
    wait_jobs([job])
    assert job.status == "done", job.error
    return Path(job.filepath), job


def png_bytes(w=800, h=400):
    fd, name = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"color=c=red:s={w}x{h}", "-frames:v", "1", name], check=True)
    data = Path(name).read_bytes()
    os.unlink(name)
    return data


def cover_dims(path):
    data = core.embedded_cover(path)
    fd, name = tempfile.mkstemp(suffix=".jpg")
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    try:
        s = probe(name, "stream=width,height")["streams"][0]
    finally:
        os.unlink(name)
    return s["width"], s["height"]


@pytest.mark.parametrize("fmt", ["mp3", "m4a", "flac", "opus"])
def test_edit_tags_and_cover_every_format(client, media_server, outdir, fmt):
    f, _ = download(media_server, f"tag-{fmt}", fmt)
    before = client.get("/api/tags", query_string={"path": str(f)}).get_json()
    assert before["title"] == "One More Time" and before["artist"] == "Daft Test" and before["editable"] and before["has_cover"]
    fields = {"title": "Nouveau Titre", "artist": "Nouvel Artiste", "album": "Mon Album", "date": "2026", "genre": "Électro", "tracknumber": "3/12"}
    cover = "data:image/png;base64," + base64.b64encode(png_bytes()).decode()
    r = client.post("/api/tags", json={"path": str(f), "fields": fields, "cover": cover, "rename": False})
    assert r.status_code == 200, r.get_json()
    after = r.get_json()["tags"]
    for k, v in fields.items():
        assert after[k] == v, (k, after[k])
    assert cover_dims(f) == (1000, 1000)                         # new cover, squared
    assert subprocess.run(["ffprobe", "-v", "error", str(f)]).returncode == 0   # file still valid
    # clearing a field removes it
    r = client.post("/api/tags", json={"path": str(f), "fields": {"genre": ""}}).get_json()
    assert r["tags"]["genre"] == "" and r["tags"]["title"] == "Nouveau Titre"


def test_rename_moves_lrc_and_updates_history(client, media_server, outdir):
    f, job = download(media_server, "tag-ren", "mp3")
    f.with_suffix(".lrc").write_text("[00:01.00] la")
    r = client.post("/api/tags", json={"path": str(f), "fields": {"title": "Get Lucky", "artist": "Daft Punk"}, "rename": True}).get_json()
    new = Path(r["path"])
    assert r["renamed"] and new.name == "Daft Punk - Get Lucky.mp3" and new.exists() and not f.exists()
    assert new.with_suffix(".lrc").exists() and not f.with_suffix(".lrc").exists()
    h = client.get("/api/history").get_json()[0]
    assert (h["filepath"], h["title"], h["channel"], h["exists"]) == (str(new), "Get Lucky", "Daft Punk", True)
    lib = core.library()
    assert [t["title"] for t in lib] == ["Get Lucky"]


def test_rename_never_overwrites(media_server, outdir):
    a, _ = download(media_server, "tag-a", "mp3", title="X - A")
    b, _ = download(media_server, "tag-b", "mp3", title="X - B")
    new = tags.rename_to_tags(b, "X", "A")
    assert new.name == "X - A (2).mp3" and a.exists() and new.exists()


def test_unsafe_characters_in_names(media_server, outdir):
    f, _ = download(media_server, "tag-unsafe", "mp3")
    new = tags.rename_to_tags(f, 'AC/DC', 'Back: In "Black"?')
    assert new.parent == f.parent and new.name == "AC_DC - Back_ In _Black__.mp3"


@pytest.mark.parametrize("fields,msg", [({"date": "hier"}, "Année"), ({"tracknumber": "trois"}, "piste")])
def test_invalid_values_refused(client, media_server, outdir, fields, msg):
    f, _ = download(media_server, f"tag-bad-{msg}", "mp3")
    r = client.post("/api/tags", json={"path": str(f), "fields": fields})
    assert r.status_code == 400 and msg in r.get_json()["error"]


def test_bad_image_and_wav_and_outside_paths(client, media_server, outdir, tmp_path):
    f, _ = download(media_server, "tag-img", "mp3")
    r = client.post("/api/tags", json={"path": str(f), "fields": {}, "cover": "data:image/png;base64," + base64.b64encode(b"not an image").decode()})
    assert r.status_code == 400 and "Image" in r.get_json()["error"]
    assert client.post("/api/tags", json={"path": str(f), "cover": "%%%"}).status_code == 400
    w, _ = download(media_server, "tag-wav", "wav")
    assert client.get("/api/tags", query_string={"path": str(w)}).get_json()["editable"] is False
    assert client.post("/api/tags", json={"path": str(w), "fields": {"title": "x"}}).status_code == 400
    outside = tmp_path / "x.mp3"
    outside.write_bytes(b"x")
    assert client.post("/api/tags", json={"path": str(outside), "fields": {"title": "x"}}).status_code == 404
