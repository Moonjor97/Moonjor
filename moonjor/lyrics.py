"""Lyrics from LRCLIB (free, no account) embedded into audio files + optional .lrc sidecar."""
from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://lrclib.net/api"
UA = "Moonjor (open-source music downloader)"
TIMEOUT = 12


def _get(path: str, params: dict):
    url = f"{API}/{path}?{urllib.parse.urlencode({k: v for k, v in params.items() if v})}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def _norm(s: str) -> str:
    s = re.sub(r"\s*[\(\[].*?[\)\]]", "", s or "")
    s = re.sub(r"\s+(feat|ft)\.?\s.*$", "", s, flags=re.I)
    return re.sub(r"[^\w]+", " ", s.lower()).strip()


def fetch(artist: str, title: str, album: str | None = None, duration: float | None = None) -> dict | None:
    """Return {"plain": str|None, "synced": str|None} or None when nothing matches."""
    if not title:
        return None
    hit = None
    if artist:
        hit = _get("get", {"artist_name": artist, "track_name": title, "album_name": album,
                           "duration": int(duration) if duration else None})
    if not hit:
        results = _get("search", {"track_name": _norm(title), "artist_name": _norm(artist) or None}) or []
        if not results and artist:
            results = _get("search", {"q": f"{artist} {title}"}) or []

        def score(r):
            s = 0.0
            if _norm(r.get("trackName", "")) == _norm(title):
                s += 2
            if artist and _norm(r.get("artistName", "")) == _norm(artist):
                s += 2
            if duration and r.get("duration"):
                diff = abs(r["duration"] - duration)
                s += 2 if diff <= 3 else 1 if diff <= 10 else -3
            if r.get("syncedLyrics"):
                s += 0.5
            return s
        results = [r for r in results if r.get("plainLyrics") or r.get("syncedLyrics") or r.get("instrumental")]
        if results:
            best = max(results, key=score)
            hit = best if score(best) >= 3 else None
    if not hit:
        return None
    if hit.get("instrumental"):
        return {"plain": None, "synced": None, "instrumental": True}
    plain = hit.get("plainLyrics") or (re.sub(r"^\[[\d:.]+\]\s?", "", hit["syncedLyrics"], flags=re.M) if hit.get("syncedLyrics") else None)
    return {"plain": plain, "synced": hit.get("syncedLyrics"), "instrumental": False}


# ── embedding ──────────────────────────────────────────────────────────────
def embed(path: str | Path, plain: str) -> bool:
    import mutagen
    p = Path(path)
    ext = p.suffix.lower()
    if ext == ".mp3":
        from mutagen.id3 import ID3, USLT, ID3NoHeaderError
        try:
            tags = ID3(p)
        except ID3NoHeaderError:
            tags = ID3()
        tags.delall("USLT")
        tags.add(USLT(encoding=3, lang="und", desc="", text=plain))
        tags.save(p)
        return True
    f = mutagen.File(p)
    if f is None:
        return False
    if ext in (".m4a", ".mp4", ".aac"):
        f.tags["\xa9lyr"] = plain
    elif ext in (".flac", ".opus", ".ogg"):
        f.tags["LYRICS"] = plain
    else:
        return False
    f.save()
    return True


def write_lrc(path: str | Path, synced: str, artist: str = "", title: str = "") -> Path:
    lrc = Path(path).with_suffix(".lrc")
    head = "".join(f"[{k}:{v}]\n" for k, v in (("ar", artist), ("ti", title)) if v)
    lrc.write_text(head + synced.strip() + "\n", encoding="utf-8")
    return lrc


def read(path: str | Path) -> dict:
    """Lyrics stored with a file: embedded text and/or sidecar .lrc."""
    import mutagen
    p = Path(path)
    plain = synced = None
    lrc = p.with_suffix(".lrc")
    if lrc.exists():
        synced = lrc.read_text("utf-8", errors="replace")
    try:
        f = mutagen.File(p)
        tags = f.tags if f is not None else None
        if tags is not None:
            ext = p.suffix.lower()
            if hasattr(tags, "getall"):                     # ID3 (mp3)
                u = tags.getall("USLT")
                plain = u[0].text if u else None
            elif ext in (".m4a", ".mp4", ".aac"):            # MP4 atoms
                plain = (tags.get("\xa9lyr") or [None])[0]
            else:                                            # Vorbis comments (flac, opus, ogg)
                for k in ("LYRICS", "UNSYNCEDLYRICS"):
                    if tags.get(k):
                        plain = tags[k][0]
                        break
    except Exception:
        pass
    if plain and not synced and re.search(r"^\[\d+:\d+", plain, re.M):
        synced = plain
    return {"plain": plain, "synced": synced}


def parse_lrc(text: str) -> list[tuple[float, str]]:
    out = []
    for line in (text or "").splitlines():
        stamps = re.findall(r"\[(\d+):(\d+(?:\.\d+)?)\]", line)
        words = re.sub(r"\[[^\]]*\]", "", line).strip()
        for m, s in stamps:
            out.append((int(m) * 60 + float(s), words))
    return sorted(out)
