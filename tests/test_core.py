"""End-to-end tests of the download engine: real yt-dlp + FFmpeg, media served locally."""
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

import mutagen
import pytest

from conftest import probe, register_video, wait_jobs
from moonjor import core


def run(url, **opts):
    job = core.queue.add(url, opts, {"title": "t"})
    wait_jobs([job])
    assert job.status == "done", job.error
    return job, Path(job.filepath)


def cover_size(path):
    data = core.embedded_cover(Path(path))
    assert data, f"no embedded cover in {path}"
    fd, name = tempfile.mkstemp(suffix=".jpg")   # closed before ffprobe reads it (Windows locks open files)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    try:
        s = probe(name, "stream=width,height")["streams"][0]
    finally:
        os.unlink(name)
    return s["width"], s["height"]


def audio_stream(path):
    return probe(path, "stream=codec_name,codec_type,bit_rate,sample_rate", ("-select_streams", "a:0"))["streams"][0]


def duration(path):
    return float(probe(path)["format"]["duration"])


def tags(path):
    t = probe(path)["format"].get("tags", {})
    return {k.lower(): v for k, v in t.items()}


def loudness(path):
    err = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", err)[-1])


# ── formats ────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("fmt,quality,codec", [
    ("mp3", "192", "mp3"), ("mp3", "320", "mp3"), ("m4a", "256", "aac"),
    ("opus", "128", "opus"), ("flac", "0", "flac"), ("wav", "0", "pcm_s16le"), ("ogg", "192", "vorbis"),
])
def test_audio_formats(media_server, outdir, fmt, quality, codec):
    url = register_video(f"fmt{fmt}{quality}", media_server)
    job, f = run(url, format=fmt, quality=quality)
    assert f.exists() and f.suffix == f".{fmt}"
    assert f.parent == outdir
    assert audio_stream(f)["codec_name"] == codec
    assert 29 < duration(f) < 31
    if fmt == "mp3":
        assert abs(int(audio_stream(f)["bit_rate"]) / 1000 - int(quality)) < 10


def test_video_mp4(media_server, outdir):
    url = register_video("video1", media_server)
    _, f = run(url, format="mp4", quality="720")
    kinds = {s["codec_type"] for s in probe(f, "stream=codec_type")["streams"]}
    assert f.suffix == ".mp4" and {"video", "audio"} <= kinds


# ── metadata & covers ──────────────────────────────────────────────────────
def test_artist_title_detection_and_filename(media_server, outdir):
    url = register_video("tags1", media_server, title="Daft Punk - Harder Better Faster [Official Video] (HD)")
    job, f = run(url, format="mp3")
    t = tags(f)
    assert t["title"] == "Harder Better Faster"
    assert t["artist"] == "Daft Punk"
    assert f.name == "Daft Punk - Harder Better Faster.mp3"
    assert job.title == "Harder Better Faster" and job.channel == "Daft Punk"


def test_no_separator_uses_cleaned_title_and_channel(media_server, outdir):
    url = register_video("tags2", media_server, title="Nightcall (Official Audio)", uploader="Kavinsky - Topic")
    _, f = run(url, format="m4a")
    t = tags(f)
    assert t["title"] == "Nightcall"
    assert t["artist"] == "Kavinsky"          # " - Topic" stripped
    assert f.name == "Kavinsky - Nightcall.m4a"


def test_youtube_music_metadata_is_kept(media_server, outdir):
    url = register_video("ytm1", media_server, title="Midnight City", track="Midnight City", artist="M83",
                         album="Hurry Up, We're Dreaming")
    _, f = run(url, format="flac")
    t = tags(f)
    assert (t["title"], t["artist"], t["album"]) == ("Midnight City", "M83", "Hurry Up, We're Dreaming")


def test_manual_tag_overrides(media_server, outdir):
    url = register_video("tags3", media_server)
    _, f = run(url, format="mp3", tags={"title": "Mon Titre", "artist": "Mon Artiste", "album": "Mon Album"})
    t = tags(f)
    assert (t["title"], t["artist"], t["album"]) == ("Mon Titre", "Mon Artiste", "Mon Album")
    assert f.name == "Mon Artiste - Mon Titre.mp3"


def test_parse_disabled_keeps_raw_title(media_server, outdir):
    core.settings_store.data["parse_artist_title"] = False
    url = register_video("tags4", media_server, title="Daft Test - Raw (Official Video)")
    _, f = run(url, format="mp3")
    assert tags(f)["title"] == "Daft Test - Raw (Official Video)"


@pytest.mark.parametrize("fmt", ["mp3", "m4a", "flac", "opus"])
def test_square_cover_embedded(media_server, outdir, fmt):
    url = register_video(f"cov{fmt}", media_server)
    _, f = run(url, format=fmt, square_cover=True)
    w, h = cover_size(f)
    assert w == h == 720


def test_cover_not_squared_when_disabled(media_server, outdir):
    url = register_video("cov-wide", media_server)
    _, f = run(url, format="mp3", square_cover=False)
    assert cover_size(f) == (1280, 720)


def test_no_cover_when_disabled(media_server, outdir):
    url = register_video("cov-none", media_server)
    _, f = run(url, format="mp3", embed_thumbnail=False)
    assert core.embedded_cover(f) is None
    assert not list(outdir.glob("*.jpg")) and not list(outdir.glob("*.webp"))


def test_wav_skips_cover_without_error(media_server, outdir):
    url = register_video("cov-wav", media_server)
    _, f = run(url, format="wav", embed_thumbnail=True)
    assert f.suffix == ".wav"


# ── processing options ─────────────────────────────────────────────────────
def test_trim(media_server, outdir):
    url = register_video("trim1", media_server)
    _, f = run(url, format="mp3", start=5, end=15)
    assert 9 < duration(f) < 11.5


def test_trim_start_only(media_server, outdir):
    url = register_video("trim2", media_server)
    _, f = run(url, format="m4a", start=20)
    assert 9 < duration(f) < 11.5


def test_normalize_loudness(media_server, outdir):
    url_a = register_video("norm-off", media_server, title="Quiet - Raw")
    url_b = register_video("norm-on", media_server, title="Quiet - Normalized")
    _, raw = run(url_a, format="mp3", normalize=False)
    _, norm = run(url_b, format="mp3", normalize=True)
    assert loudness(raw) < -25
    assert abs(loudness(norm) - (-14)) < 1.5


def test_split_chapters(media_server, outdir):
    chapters = [{"title": "Intro", "start_time": 0, "end_time": 10},
                {"title": "Drop", "start_time": 10, "end_time": 20},
                {"title": "Outro", "start_time": 20, "end_time": 30}]
    url = register_video("chap1", media_server, title="Mix - Chapters", chapters=chapters)
    run(url, format="mp3", split_chapters=True)
    parts = sorted(p.name for p in outdir.rglob("*.mp3") if p.parent != outdir)
    assert parts == ["01 - Intro.mp3", "02 - Drop.mp3", "03 - Outro.mp3"]
    for p in outdir.rglob("0*.mp3"):
        assert 9 < duration(p) < 11


def test_playlist_subfolder(media_server, outdir):
    url = register_video("pl1", media_server)
    _, f = run(url, format="mp3", playlist_title='Best of: "2026"?')
    assert f.parent == outdir / "Best of_ _2026__"


def test_custom_output_dir_and_template(media_server, outdir, tmp_path):
    url = register_video("tpl1", media_server)
    _, f = run(url, format="mp3", output_dir=str(tmp_path / "Other"), filename_template="%(id)s")
    assert f == tmp_path / "Other" / "tpl1.mp3"


# ── safety: files never clobbered, temp cleaned ────────────────────────────
def test_same_video_many_formats_in_parallel(media_server, outdir):
    url = register_video("multi", media_server)
    jobs = [core.queue.add(url, {"format": f}, {}) for f in ("mp4", "m4a", "mp3", "flac", "opus")]
    wait_jobs(jobs)
    assert all(j.status == "done" for j in jobs), [j.error for j in jobs]
    names = sorted(p.name for p in outdir.iterdir())
    assert names == [f"Daft Test - One More Time.{e}" for e in ("flac", "m4a", "mp3", "mp4", "opus")]
    assert not (outdir / ".moonjor-tmp").exists()


def test_existing_file_kept_when_skip_existing(media_server, outdir):
    url = register_video("exist1", media_server)
    _, f = run(url, format="mp3")
    f.write_bytes(b"precious")
    _, f2 = run(url, format="mp3")
    assert f2 == f and f.read_bytes() == b"precious"


def test_existing_file_replaced_when_overwrite(media_server, outdir):
    core.settings_store.data["skip_existing"] = False
    url = register_video("exist2", media_server)
    _, f = run(url, format="mp3")
    f.write_bytes(b"old")
    run(url, format="mp3")
    assert f.stat().st_size > 1000


# ── queue behaviour ────────────────────────────────────────────────────────
def test_error_is_friendly_and_retry_works(media_server, outdir):
    job = core.queue.add("moonjor-test:does-not-exist", {"format": "mp3"}, {})
    wait_jobs([job])
    assert job.status == "error"
    assert job.error == "Vidéo indisponible (supprimée ou bloquée dans ton pays)."
    register_video("does-not-exist", media_server)
    core.queue.retry(job.id)
    time.sleep(0.3)
    wait_jobs([job])
    assert job.status == "done"


def test_cancel_during_download(media_server, outdir):
    core.settings_store.data["rate_limit"] = "40K"      # make it slow enough to cancel
    url = register_video("cancel1", media_server)
    job = core.queue.add(url, {"format": "mp3"}, {})
    end = time.time() + 20
    while job.status != "downloading" or job.progress <= 0:
        assert time.time() < end
        time.sleep(0.1)
    core.queue.cancel(job.id)
    wait_jobs([job], 30)
    assert job.status == "cancelled"
    assert not list(outdir.glob("*.mp3"))
    assert not (outdir / ".moonjor-tmp").exists()


def test_cancel_queued_job_never_runs(media_server, outdir):
    core.queue.resize(1)
    core.settings_store.data["rate_limit"] = "60K"
    a = core.queue.add(register_video("q1", media_server), {"format": "mp3"}, {})
    b = core.queue.add(register_video("q2", media_server), {"format": "mp3"}, {})
    time.sleep(0.5)
    assert b.status == "queued"
    core.queue.cancel(b.id)
    core.queue.cancel(a.id)
    wait_jobs([a, b], 30)
    assert b.status == "cancelled" and b.progress == 0


def test_concurrency_limit(media_server, outdir):
    core.queue.resize(2)
    core.settings_store.data["rate_limit"] = "300K"
    jobs = [core.queue.add(register_video(f"cc{i}", media_server), {"format": "mp3"}, {}) for i in range(5)]
    peak = 0
    while any(j.status in ("queued", "downloading", "processing") for j in jobs):
        peak = max(peak, sum(j.status in ("downloading", "processing") for j in jobs))
        time.sleep(0.05)
    assert all(j.status == "done" for j in jobs)
    assert peak == 2


def test_history_and_library(media_server, outdir):
    url = register_video("lib1", media_server)
    job, f = run(url, format="mp3")
    assert core.history_store.data[0]["filepath"] == str(f)
    lib = core.library()
    assert len(lib) == 1 and lib[0]["path"] == str(f) and lib[0]["title"] == "One More Time"
    assert lib[0]["artist"] == "Daft Test" and lib[0]["ext"] == "mp3"


def test_safe_library_path_blocks_traversal(outdir):
    outdir.mkdir(parents=True)
    (outdir / "a.mp3").write_bytes(b"x")
    assert core.safe_library_path(str(outdir / "a.mp3"))
    assert core.safe_library_path(str(outdir / ".." / ".." / "etc" / "passwd")) is None
    assert core.safe_library_path("/etc/passwd") is None


def test_settings_roundtrip_and_unknown_keys_ignored(outdir):
    s = core.update_settings({"format": "flac", "concurrency": 5, "evil": 1})
    assert s["format"] == "flac" and s["concurrency"] == 5 and "evil" not in s
    assert core.queue.workers == 5


def test_friendly_errors():
    assert "anti-robot" in core.friendly_error("ERROR: [youtube] x: Sign in to confirm you\u2019re not a bot.")
    assert core.friendly_error("\x1b[0;31mERROR:\x1b[0m boom") == "boom"


# ── SponsorBlock (real API, network) ───────────────────────────────────────
@pytest.mark.network
def test_sponsorblock_removes_offtopic_segments(media_server, outdir):
    # Real video id with community segments 0-8 s and ~305.7-321 s (non-music parts)
    url = register_video("FGBhQbmPwH8", media_server, file="long.m4a", duration=321, audio_only=True)
    _, f = run(url, format="mp3", sponsorblock=True)
    d = duration(f)
    assert 290 < d < 305, d
