"""Download the Windows tools bundled with Moonjor: FFmpeg + FFprobe (LGPL build) and Deno.

    python packaging/fetch_tools.py <dest-dir>
"""
import io
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

FFMPEG = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-lgpl.zip"
DENO = "https://github.com/denoland/deno/releases/latest/download/deno-x86_64-pc-windows-msvc.zip"



for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

def fetch(url: str) -> zipfile.ZipFile:
    print(f"↓ {url}", flush=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "moonjor-build"}), timeout=300) as r:
        return zipfile.ZipFile(io.BytesIO(r.read()))


def extract(z: zipfile.ZipFile, names: dict, dest: Path):
    for member in z.namelist():
        base = member.rsplit("/", 1)[-1]
        if base in names:
            with z.open(member) as src, open(dest / names[base], "wb") as out:
                shutil.copyfileobj(src, out)
            print(f"  ✔ {names[base]}", flush=True)
            names = {k: v for k, v in names.items() if k != base}
    if names:
        raise SystemExit(f"missing in archive: {list(names)}")


def main():
    dest = Path(sys.argv[1] if len(sys.argv) > 1 else "bin")
    dest.mkdir(parents=True, exist_ok=True)
    extract(fetch(FFMPEG), {"ffmpeg.exe": "ffmpeg.exe", "ffprobe.exe": "ffprobe.exe", "LICENSE.txt": "FFMPEG-LICENSE.txt"}, dest)
    extract(fetch(DENO), {"deno.exe": "deno.exe"}, dest)


if __name__ == "__main__":
    main()
