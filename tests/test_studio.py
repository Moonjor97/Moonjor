"""Studio: import, A/B preview and remaster (real FFmpeg)."""
import subprocess
from pathlib import Path

import pytest

from conftest import ff, probe, wait_jobs
from moonjor import core, desktop, studio, tags
from moonjor.server import app


@pytest.fixture()
def client():
    app.testing = True
    return app.test_client()


@pytest.fixture(scope="session")
def song(tmp_path_factory):
    """A dull 128 kbps MP3 (nothing above 11 kHz) with tags and a cover, like an old rip."""
    d = tmp_path_factory.mktemp("song")
    ff("-f", "lavfi", "-i", "anoisesrc=d=30:c=pink:a=0.2", "-f", "lavfi", "-i", "sine=f=110:d=30",
       "-filter_complex", "[0][1]amix=inputs=2,lowpass=f=11000,pan=stereo|c0=c0|c1=c0", "-ar", "44100",
       "-c:a", "libmp3lame", "-b:a", "128k", str(d / "raw.mp3"))
    ff("-f", "lavfi", "-i", "testsrc=size=400x400", "-frames:v", "1", str(d / "cover.jpg"))
    ff("-i", str(d / "raw.mp3"), "-i", str(d / "cover.jpg"), "-map", "0:a", "-map", "1:v", "-c", "copy",
       "-id3v2_version", "3", "-disposition:v", "attached_pic", "-metadata", "title=Lumière",
       "-metadata", "artist=Nora Test", str(d / "Nora Test - Lumière.mp3"))
    (d / "Nora Test - Lumière.lrc").write_text("[00:01.00] Bonjour\n", "utf-8")
    return d / "Nora Test - Lumière.mp3"


def hf_level(path):
    """RMS level (dB) of everything above 11.5 kHz."""
    out = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af",
                          "highpass=f=11500,highpass=f=11500,astats=measure_overall=RMS_level:measure_perchannel=none",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(out.rsplit("RMS level dB:", 1)[1].split()[0])


def in_library(song, outdir):
    folder = outdir / "Importés"
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / song.name
    dest.write_bytes(song.read_bytes())
    (folder / song.with_suffix(".lrc").name).write_bytes(song.with_suffix(".lrc").read_bytes())
    return dest


def test_presets_build_valid_chains():
    st = {"channels": 2, "sample_rate": 44100}
    for p in studio.PRESETS:
        for i in studio.INTENSITY:
            chain = studio.build(p, i, st)
            assert all("=" in f or f == "adeclick" for f in chain)
    assert not any("stereotools" in f for f in studio.build("mastering", "normal", {"channels": 1}))
    with pytest.raises(ValueError):
        studio.build("nope", "normal", st)
    with pytest.raises(ValueError):
        studio.build("clarte", "extreme", st)


def test_remaster_keeps_original_tags_cover_and_lyrics(song, outdir):
    src = in_library(song, outdir)
    before = src.read_bytes()
    res = studio.remaster(src, "clarte", "fort", "flac")
    out = Path(res["path"])
    assert out.name == "Nora Test - Lumière (Remaster).flac" and out.parent == src.parent
    assert src.read_bytes() == before                                   # original untouched
    t = tags.read(out)
    assert (t["title"], t["artist"]) == ("Lumière", "Nora Test")
    assert core.embedded_cover(out)
    assert out.with_suffix(".lrc").read_text("utf-8").startswith("[00:01.00]")
    p = probe(out, "stream=sample_rate,bits_per_raw_sample,codec_name")["streams"][0]
    assert (p["codec_name"], p["sample_rate"], p["bits_per_raw_sample"]) == ("flac", "44100", "24")
    assert hf_level(out) > hf_level(src) + 4                           # the dull top end comes back
    after = studio.measure(out, [], studio.probe(out)["duration"])
    assert abs(after["I"] - res["target"]) < 1.0 and after["TP"] < -0.5   # same loudness, no clipping
    again = studio.remaster(src, "clarte", "fort", "flac")              # never overwrites
    assert Path(again["path"]).name == "Nora Test - Lumière (Remaster) 2.flac"


@pytest.mark.parametrize("fmt,ext", [("mp3", ".mp3"), ("same", ".mp3")])
def test_remaster_formats(song, outdir, fmt, ext):
    src = in_library(song, outdir)
    out = Path(studio.remaster(src, "punch", "normal", fmt)["path"])
    assert out.suffix == ext and tags.read(out)["artist"] == "Nora Test"


def test_volume_preset_targets_minus_14(song, outdir):
    src = in_library(song, outdir)
    out = Path(studio.remaster(src, "volume", "normal", "flac")["path"])
    after = studio.measure(out, [], studio.probe(out)["duration"])
    assert abs(after["I"] + 14) < 1.0


def test_preview_is_level_matched(song, outdir):
    src = in_library(song, outdir)
    pv = studio.preview(src, "mastering", "normal")
    a, b = studio.preview_file(pv["id"], "a"), studio.preview_file(pv["id"], "b")
    assert a and b and pv["length"] == 20
    assert abs(pv["after"]["I"] - pv["before"]["I"]) < 1.0             # A/B judged at equal loudness
    assert studio.preview_file("../../x", "a") is None and studio.preview_file(pv["id"], "c") is None


def test_cancel_stops_ffmpeg(song, outdir):
    src = in_library(song, outdir)
    with pytest.raises(studio.Cancelled):
        studio.remaster(src, "nettoyage", "normal", "flac", cancelled=lambda: True)
    assert not list(src.parent.glob("*Remaster*"))


def test_import_files(song, outdir, tmp_path):
    outdir.mkdir(parents=True, exist_ok=True)
    junk = tmp_path / "notes.txt"
    junk.write_text("x")
    r = studio.import_files([str(song), str(song), str(junk)], outdir)
    names = sorted(Path(p).name for p in r["imported"])
    assert names == ["Nora Test - Lumière (2).mp3", "Nora Test - Lumière.mp3"] and r["skipped"] == ["notes.txt"]
    assert (outdir / "Importés" / "Nora Test - Lumière.lrc").exists()
    inside = studio.import_files(r["imported"][:1], outdir)            # already in the library: not copied again
    assert inside["imported"] == r["imported"][:1]


# ── HTTP API ───────────────────────────────────────────────────────────────
def test_api_studio_info(client):
    d = client.get("/api/studio").get_json()
    assert [p["id"] for p in d["presets"]] == ["clarte", "punch", "volume", "nettoyage", "mastering"]
    assert set(d["outputs"]) == {"flac", "mp3", "same"}


def test_api_upload(client, song, outdir):
    data = song.read_bytes()
    r = client.put(f"/api/studio/upload?name={song.name}", data=data, content_type="application/octet-stream")
    assert r.status_code == 200
    dest = Path(r.get_json()["imported"][0])
    assert dest.parent == outdir / "Importés" and dest.read_bytes() == data
    assert any(t["path"] == str(dest) for t in core.library())
    # bad name, bad type, cross-site page
    assert client.put("/api/studio/upload?name=x.exe", data=b"1", content_type="application/octet-stream").status_code == 400
    assert client.put("/api/studio/upload?name=..%2F..%2Fx.mp3", data=b"1", content_type="application/octet-stream").status_code == 200
    assert not (outdir.parent / "x.mp3").exists()
    assert client.put(f"/api/studio/upload?name={song.name}", data=data, content_type="text/plain").status_code == 415
    assert client.put(f"/api/studio/upload?name={song.name}", data=data, content_type="application/octet-stream",
                      headers={"Origin": "https://evil.example"}).status_code == 403
    assert client.post("/api/settings", data="{}", content_type="application/octet-stream").status_code == 415


def test_api_preview_and_remaster_queue(client, song, outdir):
    src = in_library(song, outdir)
    r = client.post("/api/studio/preview", json={"path": str(src), "preset": "punch", "intensity": "leger"})
    pv = r.get_json()
    assert r.status_code == 200
    wav = client.get(f"/api/studio/preview/{pv['id']}/b")
    assert wav.status_code == 200 and wav.data[:4] == b"RIFF"
    assert client.post("/api/studio/preview", json={"path": "/etc/passwd", "preset": "punch"}).status_code == 404

    r = client.post("/api/studio/remaster", json={"paths": [str(src), "/etc/passwd"], "preset": "mastering",
                                                   "intensity": "normal", "output": "mp3"})
    ids = r.get_json()["jobs"]
    assert len(ids) == 1
    job = core.queue.jobs[ids[0]]
    wait_jobs([job])
    assert job.status == "done", job.error
    d = job.to_dict()
    assert d["format"] == "mp3" and d["channel"] == "Remaster · Mastering complet" and d["thumbnail"].startswith("/api/cover?")
    assert Path(job.filepath).name == "Nora Test - Lumière (Remaster).mp3"
    assert not core.history_store.data                                   # a remaster is not a download
    lib = {Path(t["path"]).name: t for t in core.library()}
    assert lib["Nora Test - Lumière (Remaster).mp3"]["remaster"] is True
    assert client.post("/api/studio/remaster", json={"paths": [str(src)], "preset": "x"}).status_code == 400
    assert client.post("/api/studio/remaster", json={"paths": []}).status_code == 400


def test_title_bar_colours():
    assert desktop.colorref("#100f18") == 0x180F10
    assert desktop.style_title_bar(object()) is False                    # not Windows / no handle: no-op
