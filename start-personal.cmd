@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv-personal\Scripts\python.exe" (
    py -3.12 -m venv .venv-personal || exit /b 1
)
".venv-personal\Scripts\python.exe" -m pip install -r requirements-personal.txt || exit /b 1
echo Open http://127.0.0.1:8765 after startup. Press Ctrl+C to stop.
".venv-personal\Scripts\python.exe" -m research.local
