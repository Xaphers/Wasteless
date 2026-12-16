@echo off
title WasteLess AI — 1-Click Server & Dashboard
cd /d "%~dp0backend"

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Membuat virtual environment Python...
    python -m venv .venv
)

echo [2/3] Memeriksa dependensi inti backend...
.venv\Scripts\python.exe -c "import fastapi, uvicorn, pydantic" 2>nul
if errorlevel 1 (
    .venv\Scripts\pip.exe install -r requirements.txt
)

echo [3/3] Menjalankan WasteLess AI Server + Dashboard di http://127.0.0.1:8000 ...
start "" http://127.0.0.1:8000
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
pause
