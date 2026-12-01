"""Starts Moonjor for the UI test: real app, real yt-dlp/FFmpeg, plus fake test videos
reachable at https://www.youtube.com/watch?v=<id> (ids starting with 'e2e')."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import conftest  # noqa: E402  (sets MOONJOR_HOME)
import yt_dlp  # noqa: E402
from moonjor import core  # noqa: E402
from moonjor.server import app  # noqa: E402

base = next(conftest.media_server.__wrapped__())
for i, title in enumerate(["Daft Test - One More Time (Official Video)", "Kavinsky Test - Nightcall [Lyrics]"]):
    conftest.register_video(f"e2eTrack{i:03d}", base, title=title,
                            chapters=[{"title": "Intro", "start_time": 0, "end_time": 10},
                                      {"title": "Main", "start_time": 10, "end_time": 30}])

real = yt_dlp.YoutubeDL.extract_info


def extract_info(self, url, download=True, *a, **kw):
    if isinstance(url, str) and "v=e2e" in url:
        url = conftest.TEST_PREFIX + url.split("v=")[1][:11]
    if isinstance(url, str) and url.startswith(conftest.TEST_PREFIX):
        import copy
        return self.process_ie_result(copy.deepcopy(conftest.FAKE_VIDEOS[url[len(conftest.TEST_PREFIX):]]), download=download)
    return real(self, url, download, *a, **kw)


yt_dlp.YoutubeDL.extract_info = extract_info

from moonjor import lyrics  # noqa: E402
SYNCED = "\n".join(f"[00:{i * 2:02d}.00] Ligne de test numéro {i + 1}" for i in range(14))
lyrics.fetch = lambda artist, title, album=None, duration=None: {"plain": SYNCED, "synced": SYNCED, "instrumental": False}
core.settings_store.data = {**core.DEFAULT_SETTINGS, "output_dir": tempfile.mkdtemp(prefix="moonjor-e2e-"),
                            "sponsorblock": False, "rate_limit": "150K"}
app.run("127.0.0.1", int(os.environ.get("PORT", 8798)), threaded=True)
