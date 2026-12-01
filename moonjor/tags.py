"""Read and edit tags (title, artist, album, year, genre, track, cover) of library files."""
from __future__ import annotations

import base64
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

FIELDS = ("title", "artist", "album", "date", "genre", "tracknumber")
EDITABLE_EXT = {".mp3", ".m4a", ".flac", ".opus", ".ogg"}
MP4_KEYS = {"title": "\xa9nam", "artist": "\xa9ART", "album": "\xa9alb", "date": "\xa9day", "genre": "\xa9gen"}


def read(path: Path) -> dict:
    import mutagen
    out = {k: "" for k in FIELDS}
    f = mutagen.File(path, easy=True)
    if f is not None and f.tags is not None:
        for k in FIELDS:
            try:
                v = f.tags.get(k)
            except Exception:
                v = None
            if v:
                out[k] = str(v[0])
    out["editable"] = path.suffix.lower() in EDITABLE_EXT
    out["duration"] = getattr(getattr(f, "info", None), "length", None)
    return out


def square_jpeg(image: bytes, size: int = 1000) -> bytes:
    """Centre-crop any image to a square JPEG (album-cover style) with FFmpeg."""
    with tempfile.TemporaryDirectory() as d:
        src, dst = Path(d) / "in", Path(d) / "out.jpg"
        src.write_bytes(image)
        cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", str(src), "-frames:v", "1", "-vf",
               f"crop='min(iw,ih)':'min(iw,ih)',scale={size}:{size}:flags=lanczos", "-q:v", "2", str(dst)]
        r = subprocess.run(cmd, capture_output=True)
        if r.returncode != 0 or not dst.exists():
            raise ValueError("Image illisible (formats acceptés : JPEG, PNG, WebP)")
        return dst.read_bytes()


def write(path: Path, fields: dict, cover: bytes | None = None) -> None:
    import mutagen
    ext = path.suffix.lower()
    if ext not in EDITABLE_EXT:
        raise ValueError("Ce format ne permet pas de modifier les tags")
    fields = {k: str(v).strip() for k, v in fields.items() if k in FIELDS and v is not None}
    if "tracknumber" in fields and fields["tracknumber"] and not re.fullmatch(r"\d{1,3}(/\d{1,3})?", fields["tracknumber"]):
        raise ValueError("Numéro de piste invalide (ex : 3 ou 3/12)")
    if "date" in fields and fields["date"] and not re.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?", fields["date"]):
        raise ValueError("Année invalide (ex : 2026)")

    if ext == ".mp3":
        from mutagen.easyid3 import EasyID3
        from mutagen.id3 import APIC, ID3, ID3NoHeaderError
        try:
            easy = EasyID3(path)
        except ID3NoHeaderError:
            ID3().save(path)
            easy = EasyID3(path)
        for k, v in fields.items():
            if v:
                easy[k] = v
            elif k in easy:
                del easy[k]
        easy.save(v2_version=3)
        if cover:
            tags = ID3(path)
            tags.delall("APIC")
            tags.add(APIC(encoding=3, mime="image/jpeg", type=3, desc="Cover", data=cover))
            tags.save(v2_version=3)
        return

    f = mutagen.File(path)
    if f is None:
        raise ValueError("Fichier illisible")
    if f.tags is None:
        f.add_tags()
    if ext == ".m4a":
        from mutagen.mp4 import MP4Cover
        for k, v in fields.items():
            if k == "tracknumber":
                if v:
                    n, _, total = v.partition("/")
                    f.tags["trkn"] = [(int(n), int(total or 0))]
                else:
                    f.tags.pop("trkn", None)
            elif v:
                f.tags[MP4_KEYS[k]] = [v]
            else:
                f.tags.pop(MP4_KEYS[k], None)
        if cover:
            f.tags["covr"] = [MP4Cover(cover, imageformat=MP4Cover.FORMAT_JPEG)]
    else:  # Vorbis comments: flac / opus / ogg
        for k, v in fields.items():
            key = k.upper()
            if v:
                f.tags[key] = [v]
            elif key in f.tags:
                del f.tags[key]
        if cover:
            from mutagen.flac import Picture
            pic = Picture()
            pic.type, pic.mime, pic.desc, pic.data = 3, "image/jpeg", "Cover", cover
            if ext == ".flac":
                f.clear_pictures()
                f.add_picture(pic)
            else:
                f.tags["METADATA_BLOCK_PICTURE"] = [base64.b64encode(pic.write()).decode()]
    f.save()


def safe_name(text: str) -> str:
    text = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", text).strip(" .")
    return text[:150] or "Sans titre"


def rename_to_tags(path: Path, artist: str, title: str) -> Path:
    """Rename "Artiste - Titre.ext" (and its .lrc); never overwrites another file."""
    base = safe_name(f"{artist} - {title}" if artist else title)
    dest = path.with_name(base + path.suffix)
    if dest == path:
        return path
    n = 2
    while dest.exists():
        dest = path.with_name(f"{base} ({n}){path.suffix}")
        n += 1
    os.replace(path, dest)
    lrc = path.with_suffix(".lrc")
    if lrc.exists():
        shutil.move(str(lrc), dest.with_suffix(".lrc"))
    return dest
