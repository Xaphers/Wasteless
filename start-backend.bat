@echo off
cd /d "%~dp0backend"
echo Starting WasteLess AI Backend on http://127.0.0.1:8000 ...
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
pause
