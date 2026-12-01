@echo off
cd /d "%~dp0"
if not exist .venv (
  echo Installation de Moonjor...
  py -3 -m venv .venv || python -m venv .venv
  call .venv\Scripts\activate.bat
  python -m pip install --upgrade pip >nul
  pip install -r requirements.txt pywebview
) else (
  call .venv\Scripts\activate.bat
  pip install -q --upgrade yt-dlp
)
python run.py %*
