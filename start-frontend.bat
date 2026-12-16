@echo off
cd /d "%~dp0frontend"
if not exist "node_modules" (
    echo Installing frontend dependencies...
    npm.cmd install
)
echo Starting WasteLess React + Vite Frontend on http://localhost:5173 ...
npm.cmd run dev
pause
