@echo off
cd /d "%~dp0"
if exist .venv\Scripts\python.exe (
  .venv\Scripts\python.exe nexus.py --open %*
  goto done
)
where py >nul 2>nul
if not errorlevel 1 (
  py -3 nexus.py --open %*
  goto done
)
where python >nul 2>nul
if not errorlevel 1 (
  python nexus.py --open %*
  goto done
)
echo Python fehlt. Bitte Python 3.10 oder neuer installieren:
echo https://www.python.org/downloads/
:done
pause
