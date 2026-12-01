"""Log file + bug-report text (shown to the user before anything is sent anywhere)."""
from __future__ import annotations

import logging
import logging.handlers
import os
import platform
import re
from collections import deque
from pathlib import Path

from . import __version__
from .paths import APP_DIR, FROZEN

LOG_FILE = APP_DIR / "moonjor.log"
log = logging.getLogger("moonjor")
recent_errors: deque[dict] = deque(maxlen=15)
ISSUES_URL = "https://github.com/moonjor97/Moonjor/issues/new"


def setup_logging():
    if any(isinstance(h, logging.handlers.RotatingFileHandler) for h in log.handlers):
        return
    APP_DIR.mkdir(parents=True, exist_ok=True)
    h = logging.handlers.RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=2, encoding="utf-8")
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    log.addHandler(h)
    log.setLevel(logging.INFO)


def anonymize(text: str) -> str:
    """Hide the user's name and personal folders from paths."""
    text = str(text or "")
    home = str(Path.home())
    for variant in {home, home.replace("\\", "/"), home.replace("/", "\\")}:
        if variant and len(variant) > 3:
            text = text.replace(variant, "~")
    user = os.environ.get("USERNAME") or os.environ.get("USER")
    if user and len(user) > 2:
        text = re.sub(rf"(?i)([\\/]){re.escape(user)}([\\/])", r"\1<utilisateur>\2", text)
    return text


def record_error(kind: str, message: str, url: str = "", raw: str = ""):
    item = {"kind": kind, "message": anonymize(message), "url": url, "raw": anonymize(raw)[:1500]}
    recent_errors.appendleft(item)
    log.warning("%s: %s | %s | %s", kind, url, message, raw[:500])


def report(description: str = "", job_error: dict | None = None) -> dict:
    import shutil

    import yt_dlp

    from . import core
    js = next(iter(core.js_runtimes()), None)
    lines = [
        "### Description", description.strip() or "_(décris ce qui s'est passé)_", "",
        "### Environnement",
        f"- Moonjor : {__version__} ({'application installée' if FROZEN else 'code source'})",
        f"- Système : {platform.system()} {platform.release()} ({platform.version()[:40]}) {platform.machine()}",
        f"- Python : {platform.python_version()}",
        f"- yt-dlp : {yt_dlp.version.__version__}",
        f"- FFmpeg : {'oui' if shutil.which('ffmpeg') else 'non'} · moteur JS : {js or 'aucun'}",
        f"- Format : {core.get_settings().get('format')} · cookies : {core.get_settings().get('cookies_browser') or 'non'}",
    ]
    errors = [job_error] if job_error else list(recent_errors)[:5]
    if errors:
        lines += ["", "### Erreurs récentes"]
        for e in errors:
            lines.append(f"- **{e.get('kind', 'erreur')}** {e.get('url', '')}\n  {e.get('message', '')}")
            if e.get("raw") and e.get("raw") != e.get("message"):
                lines.append(f"  ```\n  {e['raw'][:600]}\n  ```")
    body = anonymize("\n".join(lines))
    title = "Problème : " + (description.strip().splitlines()[0][:70] if description.strip() else
                             (errors[0]["message"][:70] if errors else "à décrire"))
    from urllib.parse import urlencode
    url = f"{ISSUES_URL}?{urlencode({'title': title, 'body': body[:6000]})}"
    return {"title": title, "body": body, "url": url, "log": str(LOG_FILE)}
