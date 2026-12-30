@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ============================================
echo   SHARINGAN - Setup and Launch (Windows)
echo ============================================

if not exist ".venv\Scripts\python.exe" (
    echo [1/4] Creating Python virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment. Ensure Python 3.11+ is installed.
        pause
        exit /b 1
    )
) else (
    echo [1/4] Virtual environment found.
)

echo [2/4] Installing/verifying Python dependencies...
".venv\Scripts\python.exe" -m pip install --quiet -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install Python dependencies.
    pause
    exit /b 1
)

if not exist "frontend\dist\index.html" (
    echo [3/4] Building frontend bundle...
    where npm >nul 2>&1
    if errorlevel 1 (
        echo WARNING: npm not found. Install Node.js 18+ and run: cd frontend ^&^& npm install ^&^& npm run build
    ) else (
        pushd frontend
        if not exist "node_modules" call npm install
        call npm run build
        popd
    )
) else (
    echo [3/4] Frontend bundle already built.
)

echo [4/4] Starting SHARINGAN at http://127.0.0.1:8000 ...
set SHARINGAN_OPEN_BROWSER=1
".venv\Scripts\python.exe" app.py
