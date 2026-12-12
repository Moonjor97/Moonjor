"""Studio: import audio files and remaster them with FFmpeg.

A remaster never touches the original: it is written next to it as « Titre (Remaster).ext ».
Each preset is a classic mastering chain (EQ → dynamics → gain → limiter). The output keeps the
original's loudness (so the change is judged on sound, not volume), except « Volume homogène »
which brings every track to -14 LUFS, and « Mastering complet » which lifts quiet tracks to -11 LUFS.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import uuid
from pathlib import Path
from typing import Callable

from .paths import CACHE_DIR

AUDIO_EXT = {".mp3", ".m4a", ".flac", ".opus", ".ogg", ".wav", ".aac"}
IMPORT_FOLDER = "Importés"
SUFFIX = " (Remaster)"
PREVIEW_SECONDS = 20
CEILING = 0.87            # limiter ceiling, about -1.2 dBFS: leaves room for MP3/AAC encoding
NO_WINDOW = 0x08000000 if os.name == "nt" else 0   # no console flash from the windowed app

INTENSITY = {"leger": 0.6, "normal": 1.0, "fort": 1.5}

# Output: (extension, ffmpeg muxer, codec args)
ENCODERS = {
    "flac": (".flac", "flac", ["-c:a", "flac", "-sample_fmt", "s32", "-bits_per_raw_sample", "24"]),
    "mp3": (".mp3", "mp3", ["-c:a", "libmp3lame", "-b:a", "320k", "-id3v2_version", "3"]),
    "m4a": (".m4a", "ipod", ["-c:a", "aac", "-b:a", "256k"]),
    "opus": (".opus", "opus", ["-c:a", "libopus", "-b:a", "192k", "-ar", "48000"]),
    "ogg": (".ogg", "ogg", ["-c:a", "libvorbis", "-q:a", "8"]),
    "wav": (".wav", "wav", ["-c:a", "pcm_s24le"]),
}
OUTPUTS = {"flac": "FLAC 24 bits", "mp3": "MP3 320 kbps", "same": "Même format que l'original"}


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def _keep(orig: float) -> float:
    return _clamp(orig, -24, -7)


PRESETS: dict[str, dict] = {
    "clarte": {
        "name": "Clarté",
        "desc": "Ravive les aigus et la voix d'un son étouffé.",
        "chain": lambda k, st: [
            "highpass=f=28",
            f"equalizer=f=280:t=q:w=1.0:g={-1.5 * k:.2f}",
            f"equalizer=f=3200:t=q:w=1.2:g={2.0 * k:.2f}",
            f"treble=g={2.5 * k:.2f}:f=9000:w=0.6",
            f"aexciter=amount={0.8 * k:.2f}:drive=6:freq=8000:ceil=18000",
        ],
        "target": _keep,
    },
    "punch": {
        "name": "Punch",
        "desc": "Des basses plus présentes et plus de pêche.",
        "chain": lambda k, st: [
            "highpass=f=25",
            f"bass=g={3.0 * k:.2f}:f=85:w=0.7",
            f"equalizer=f=420:t=q:w=1.0:g={-1.2 * k:.2f}",
            f"acompressor=threshold=-20dB:ratio={1.5 + k:.2f}:attack=15:release=180:knee=6",
        ],
        "target": _keep,
    },
    "volume": {
        "name": "Volume homogène",
        "desc": "Tous tes titres au même niveau sonore (-14 LUFS), sans toucher au son.",
        "chain": lambda k, st: [],
        "target": lambda orig: -14.0,
    },
    "nettoyage": {
        "name": "Nettoyage",
        "desc": "Réduit le souffle, les clics et les grésillements.",
        "chain": lambda k, st: [
            "highpass=f=30",
            "adeclick",
            f"afftdn=nr={6 + 6 * k:.1f}:nf=-45:tn=1",
        ],
        "target": _keep,
    },
    "mastering": {
        "name": "Mastering complet",
        "desc": "Clarté, punch, largeur stéréo et volume pro, combinés.",
        "chain": lambda k, st: [
            "highpass=f=25",
            f"bass=g={2.0 * k:.2f}:f=85:w=0.7",
            f"equalizer=f=300:t=q:w=1.0:g={-1.2 * k:.2f}",
            f"equalizer=f=3200:t=q:w=1.2:g={1.5 * k:.2f}",
            f"treble=g={2.0 * k:.2f}:f=9000:w=0.6",
            f"aexciter=amount={0.5 * k:.2f}:drive=6:freq=8000:ceil=18000",
            f"acompressor=threshold=-18dB:ratio={1.4 + 0.6 * k:.2f}:attack=20:release=200:knee=6",
        ] + ([f"stereotools=slev={1 + 0.12 * k:.3f}"] if st.get("channels") == 2 else []),
        "target": lambda orig: _clamp(max(orig, -11.0), -24, -7),
    },
}


class Cancelled(Exception):
    pass


# ── FFmpeg helpers ─────────────────────────────────────────────────────────
def probe(path: Path) -> dict:
    """Duration, sample rate and channels of the first audio stream."""
    cmd = ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
           "stream=sample_rate,channels,codec_name:format=duration", "-of", "json", str(path)]
    r = subprocess.run(cmd, capture_output=True, text=True, creationflags=NO_WINDOW)
    try:
        d = json.loads(r.stdout or "{}")
        s = (d.get("streams") or [{}])[0]
        return {"duration": float(d.get("format", {}).get("duration") or 0), "sample_rate": int(s.get("sample_rate") or 0),
                "channels": int(s.get("channels") or 0), "codec": s.get("codec_name") or ""}
    except (ValueError, TypeError):
        return {"duration": 0.0, "sample_rate": 0, "channels": 0, "codec": ""}


def _run(args: list[str], duration: float, on_progress: Callable[[float], None] | None = None,
         cancelled: Callable[[], bool] | None = None) -> str:
    """Run ffmpeg, report progress (0..1), stop it when cancelled; returns its log."""
    with tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace") as log:
        p = subprocess.Popen(["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-progress", "pipe:1", "-y", *args],
                             stdout=subprocess.PIPE, stderr=log, text=True, creationflags=NO_WINDOW)
        try:
            for line in p.stdout:
                if cancelled and cancelled():
                    p.kill()
                    raise Cancelled()
                if on_progress and duration > 0 and line.startswith("out_time_us="):
                    try:
                        on_progress(_clamp(int(line.split("=", 1)[1]) / 1e6 / duration, 0, 1))
                    except ValueError:
                        pass
            p.wait()
        finally:
            if p.poll() is None:
                p.kill()
        log.seek(0)
        text = log.read()
    if cancelled and cancelled():
        raise Cancelled()
    if p.returncode != 0:
        lines = [l for l in text.strip().splitlines() if l.strip()]
        raise RuntimeError("FFmpeg a échoué : " + (lines[-1] if lines else f"code {p.returncode}"))
    return text


def _trim(ss: float | None, t: float | None) -> list[str]:
    return (["-ss", f"{ss:.3f}"] if ss else []) + (["-t", f"{t:.3f}"] if t else [])


def _num(v) -> float | None:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return None if f != f or f in (float("inf"), float("-inf")) else f


def measure(src: Path, chain: list[str], duration: float, ss=None, t=None, on_progress=None, cancelled=None) -> dict:
    """Integrated loudness (LUFS) and true peak (dBTP) of src after the given filter chain."""
    af = ",".join(chain + ["loudnorm=I=-14:TP=-1:LRA=11:print_format=json"])
    log = _run([*_trim(ss, t), "-i", str(src), "-map", "0:a:0", "-af", af, "-f", "null", "-"],
               t or duration, on_progress, cancelled)
    blocks = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", log)
    if not blocks:
        return {"I": None, "TP": None}
    d = json.loads(blocks[-1])
    return {"I": _num(d.get("input_i")), "TP": _num(d.get("input_tp"))}


def _final_chain(chain: list[str], gain_db: float) -> list[str]:
    return chain + [f"volume={gain_db:.2f}dB", f"alimiter=limit={CEILING}:attack=5:release=80:level=false:latency=true"]


def build(preset: str, intensity: str, stream: dict) -> list[str]:
    if preset not in PRESETS:
        raise ValueError("Préréglage inconnu")
    if intensity not in INTENSITY:
        raise ValueError("Intensité inconnue")
    return PRESETS[preset]["chain"](INTENSITY[intensity], stream)


def output_path(src: Path, fmt: str) -> Path:
    """« Titre (Remaster).ext » next to the source, never overwriting anything."""
    ext = ENCODERS[_encoder_key(src, fmt)][0]
    stem = src.stem.removesuffix(SUFFIX)
    dest = src.with_name(f"{stem}{SUFFIX}{ext}")
    n = 2
    while dest.exists():
        dest = src.with_name(f"{stem}{SUFFIX} {n}{ext}")
        n += 1
    return dest


def _encoder_key(src: Path, fmt: str) -> str:
    if fmt not in OUTPUTS:
        raise ValueError("Format de sortie inconnu")
    if fmt != "same":
        return fmt
    ext = src.suffix.lower().lstrip(".")
    return ext if ext in ENCODERS else "flac"


def copy_tags(src: Path, dst: Path):
    """FFmpeg copies the text tags; the cover and the .lrc lyrics are copied here."""
    from . import core, tags
    cover = core.embedded_cover(src)
    if cover and dst.suffix.lower() in tags.EDITABLE_EXT:
        try:
            tags.write(dst, {}, cover)
        except Exception:
            pass
    lrc = src.with_suffix(".lrc")
    if lrc.exists():
        shutil.copyfile(lrc, dst.with_suffix(".lrc"))


# ── remaster ───────────────────────────────────────────────────────────────
def remaster(src: Path, preset: str = "mastering", intensity: str = "normal", fmt: str = "flac",
             on_progress: Callable[[float, str], None] | None = None, cancelled: Callable[[], bool] | None = None) -> dict:
    """Write the remastered file next to src. Returns {path, before, after, gain}."""
    src = Path(src)
    st = probe(src)
    if not st["channels"]:
        raise ValueError("Aucune piste audio dans ce fichier")
    chain = build(preset, intensity, st)
    key = _encoder_key(src, fmt)
    ext, muxer, codec = ENCODERS[key]
    dur = st["duration"]
    step = lambda lo, hi, label: (lambda f: on_progress and on_progress(lo + (hi - lo) * f, label))  # noqa: E731

    before = measure(src, [], dur, on_progress=step(0, 15, "Analyse de l'original"), cancelled=cancelled)
    processed = measure(src, chain, dur, on_progress=step(15, 50, "Analyse du traitement"), cancelled=cancelled) if chain else before
    target = PRESETS[preset]["target"](before["I"] if before["I"] is not None else -14.0)
    gain = _clamp(target - processed["I"], -20, 20) if processed["I"] is not None else 0.0

    dest = output_path(src, fmt)
    part = dest.with_name(dest.name + ".part")
    args = ["-i", str(src), "-map", "0:a:0", "-map_metadata", "0", "-af", ",".join(_final_chain(chain, gain)), *codec]
    if key != "opus" and st["sample_rate"]:
        args += ["-ar", str(st["sample_rate"])]
    try:
        _run([*args, "-f", muxer, str(part)], dur, step(50, 98, "Remasterisation"), cancelled)
        os.replace(part, dest)
    finally:
        part.unlink(missing_ok=True)
    copy_tags(src, dest)
    if on_progress:
        on_progress(100, "Terminé")
    return {"path": str(dest), "before": before, "target": target, "gain": round(gain, 2)}


# ── A/B preview ────────────────────────────────────────────────────────────
PREVIEW_DIR = CACHE_DIR / "studio"
_previews_lock = threading.Lock()


def preview(src: Path, preset: str, intensity: str) -> dict:
    """Two short WAV clips of the same passage: the original, and the remaster at the same loudness."""
    src = Path(src)
    st = probe(src)
    if not st["channels"]:
        raise ValueError("Aucune piste audio dans ce fichier")
    chain = build(preset, intensity, st)
    dur = st["duration"]
    t = min(PREVIEW_SECONDS, dur) if dur else PREVIEW_SECONDS
    ss = _clamp(dur * 0.35, 0, max(0.0, dur - t)) if dur else 0.0

    pid = uuid.uuid4().hex[:12]
    out = PREVIEW_DIR / pid
    with _previews_lock:
        PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
        for old in sorted(PREVIEW_DIR.iterdir(), key=lambda p: p.stat().st_mtime)[:-6]:
            shutil.rmtree(old, ignore_errors=True)
        out.mkdir()
    rate = ["-ar", str(st["sample_rate"])] if st["sample_rate"] else []

    before = measure(src, [], dur, ss, t)
    _run([*_trim(ss, t), "-i", str(src), "-map", "0:a:0", "-c:a", "pcm_s16le", *rate, str(out / "a.wav")], t)
    processed = measure(src, chain, dur, ss, t) if chain else before
    target = PRESETS[preset]["target"](before["I"] if before["I"] is not None else -14.0)
    if preset != "volume":   # the comparison is fair only at equal loudness
        target = before["I"] if before["I"] is not None else target
    gain = _clamp(target - processed["I"], -20, 20) if processed["I"] is not None else 0.0
    _run([*_trim(ss, t), "-i", str(src), "-map", "0:a:0", "-af", ",".join(_final_chain(chain, gain)),
          "-c:a", "pcm_s16le", *rate, str(out / "b.wav")], t)
    after = measure(out / "b.wav", [], t)
    return {"id": pid, "start": round(ss, 2), "length": round(t, 2), "before": before, "after": after}


def preview_file(pid: str, which: str) -> Path | None:
    if not re.fullmatch(r"[0-9a-f]{12}", pid or "") or which not in ("a", "b"):
        return None
    p = PREVIEW_DIR / pid / f"{which}.wav"
    return p if p.is_file() else None


# ── import ─────────────────────────────────────────────────────────────────
def import_dir(library_root: Path) -> Path:
    d = Path(library_root) / IMPORT_FOLDER
    d.mkdir(parents=True, exist_ok=True)
    return d


def safe_filename(name: str) -> str:
    name = Path(str(name).replace("\\", "/")).name
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", name).strip(" .")
    return name[:180]


def free_dest(folder: Path, name: str) -> Path:
    dest = folder / name
    stem, ext = dest.stem, dest.suffix
    n = 2
    while dest.exists():
        dest = folder / f"{stem} ({n}){ext}"
        n += 1
    return dest


def import_files(paths: list[str], library_root: Path) -> dict:
    """Copy audio files from anywhere on the computer into the library's « Importés » folder."""
    root = Path(library_root).resolve()
    folder = import_dir(root)
    done, skipped = [], []
    for raw in paths:
        p = Path(raw)
        if not p.is_file() or p.suffix.lower() not in AUDIO_EXT:
            skipped.append(p.name)
            continue
        try:
            p.resolve().relative_to(root)   # already in the library: nothing to copy
            done.append(str(p.resolve()))
            continue
        except ValueError:
            pass
        dest = free_dest(folder, safe_filename(p.name))
        shutil.copy2(p, dest)
        lrc = p.with_suffix(".lrc")
        if lrc.exists():
            shutil.copyfile(lrc, dest.with_suffix(".lrc"))
        done.append(str(dest))
    return {"imported": done, "skipped": skipped}
