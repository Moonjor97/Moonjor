# PyInstaller spec — build with:  pyinstaller packaging/moonjor.spec --noconfirm
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

ROOT = Path(SPECPATH).resolve().parent
WINDOWS = sys.platform == "win32"

datas = [(str(ROOT / "moonjor" / "static"), "moonjor/static")]
datas += collect_data_files("yt_dlp_ejs")          # JavaScript challenge solvers used by yt-dlp
datas += copy_metadata("yt-dlp")                    # lets the updater know which yt-dlp the app ships
hiddenimports = collect_submodules("yt_dlp_ejs") + ["mutagen", "moonjor.updater", "moonjor.lyrics", "moonjor.notify"]
if WINDOWS:
    hiddenimports += ["winotify", "pystray._win32", "PIL.Image"]

a = Analysis(
    [str(ROOT / "run.py")],
    pathex=[str(ROOT)],
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["pytest", "matplotlib", "numpy"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="Moonjor",
    console=False,
    icon=str(ROOT / "packaging" / "moonjor.ico"),
    version=str(ROOT / "packaging" / "version_info.txt") if WINDOWS else None,
)
coll = COLLECT(exe, a.binaries, a.datas, name="Moonjor")
