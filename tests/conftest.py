"""Fixtures: an isolated Moonjor home, real media served over local HTTP,
and a fake YouTube extractor so the *real* yt-dlp + FFmpeg pipeline runs offline."""
import functools
import http.server
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import pytest

_HOME = tempfile.mkdtemp(prefix="moonjor-test-home-")
os.environ["MOONJOR_HOME"] = _HOME
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import yt_dlp  # noqa: E402
from moonjor import core  # noqa: E402

TEST_PREFIX = "moonjor-test:"


def ff(*args):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], check=True)


def probe(path, entries="format=duration:format_tags", extra=()):
    out = subprocess.run(["ffprobe", "-v", "error", *extra, "-show_entries", entries, "-of", "json", str(path)],
                         capture_output=True, text=True, check=True).stdout
    import json
    return json.loads(out)


@pytest.fixture(scope="session")
def media_server():
    """Serve generated media (video 30 s, video 321 s, non-square thumbnail) on 127.0.0.1."""
    root = Path(tempfile.mkdtemp(prefix="moonjor-media-"))
    # 30 s clip, quiet tone (-30 dBFS) so loudness normalisation is measurable
    ff("-f", "lavfi", "-i", "sine=frequency=440:duration=30", "-f", "lavfi", "-i", "testsrc=size=640x360:rate=25:duration=30",
       "-af", "volume=-27dB", "-shortest", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-b:a", "192k",
       str(root / "short.mp4"))
    # 321 s audio-only m4a, same length as the real Daft Punk clip (for SponsorBlock)
    ff("-f", "lavfi", "-i", "sine=frequency=330:duration=321", "-c:a", "aac", "-b:a", "96k", str(root / "long.m4a"))
    ff("-f", "lavfi", "-i", "testsrc=size=1280x720", "-frames:v", "1", str(root / "thumb.jpg"))

    handler = functools.partial(_QuietHandler, directory=str(root))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    """Static server with HTTP Range support, like YouTube's media servers."""

    def log_message(self, *a):
        pass

    def send_head(self):
        rng = self.headers.get("Range")
        path = self.translate_path(self.path)
        if not rng or not os.path.isfile(path):
            return super().send_head()
        size = os.path.getsize(path)
        start, _, end = rng.replace("bytes=", "").partition("-")
        start = int(start or 0)
        end = min(int(end) if end else size - 1, size - 1)
        if start >= size:
            self.send_error(416)
            return None
        f = open(path, "rb")
        f.seek(start)
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        self._remaining = end - start + 1
        return f

    def copyfile(self, source, outputfile):
        remaining = getattr(self, "_remaining", None)
        if remaining is None:
            return super().copyfile(source, outputfile)
        while remaining > 0:
            chunk = source.read(min(65536, remaining))
            if not chunk:
                break
            outputfile.write(chunk)
            remaining -= len(chunk)


FAKE_VIDEOS = {}


def register_video(vid, base, *, file="short.mp4", title="Daft Test - One More Time (Official Video)",
                   duration=30, chapters=None, uploader="Daft Test - Topic", audio_only=False, **extra):
    url = f"{base}/{file}"
    fmt = {"format_id": "a" if audio_only else "av", "url": url, "ext": file.rsplit(".", 1)[1], "protocol": "http",
           "acodec": "aac", "vcodec": "none" if audio_only else "h264", "tbr": 300}
    if not audio_only:
        fmt.update(width=640, height=360)
    FAKE_VIDEOS[vid] = {
        "id": vid, "title": title, "formats": [fmt], "duration": duration,
        "thumbnails": [{"url": f"{base}/thumb.jpg", "width": 1280, "height": 720, "id": "0"}],
        "chapters": chapters, "uploader": uploader, "channel": uploader, "upload_date": "20010307",
        "webpage_url": f"https://www.youtube.com/watch?v={vid}", "extractor": "youtube", "extractor_key": "Youtube",
        **extra,
    }
    return TEST_PREFIX + vid


@pytest.fixture(autouse=True)
def fake_extractor(monkeypatch):
    real = yt_dlp.YoutubeDL.extract_info

    def extract_info(self, url, download=True, *a, **kw):
        if isinstance(url, str) and url.startswith(TEST_PREFIX):
            vid = url[len(TEST_PREFIX):]
            if vid not in FAKE_VIDEOS:
                raise yt_dlp.utils.DownloadError("ERROR: [youtube] x: Video unavailable")
            import copy
            return self.process_ie_result(copy.deepcopy(FAKE_VIDEOS[vid]), download=download)
        return real(self, url, download, *a, **kw)

    monkeypatch.setattr(yt_dlp.YoutubeDL, "extract_info", extract_info)


@pytest.fixture()
def outdir(tmp_path):
    """Fresh output directory + default settings for every test."""
    core.settings_store.data = {**core.DEFAULT_SETTINGS, "output_dir": str(tmp_path / "Music"), "sponsorblock": False, "lyrics": False, "notifications": False}
    core.history_store.data = []
    core.queue.jobs.clear()
    core.queue.order.clear()
    core.queue.resize(3)
    return tmp_path / "Music"


def wait_jobs(jobs, timeout=120):
    end = time.time() + timeout
    while time.time() < end:
        if all(j.status in ("done", "error", "cancelled") for j in jobs):
            return
        time.sleep(0.2)
    raise TimeoutError([j.to_dict() for j in jobs])
