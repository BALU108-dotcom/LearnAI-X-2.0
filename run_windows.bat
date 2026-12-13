@echo off
setlocal
cd /d "%~dp0backend"

echo [1/4] Checking Python...
python --version
if errorlevel 1 (
  echo Python was not found. Install Python 3.10+ and enable Add Python to PATH.
  pause
  exit /b 1
)

echo [2/4] Creating virtual environment...
if not exist .venv python -m venv .venv
if errorlevel 1 (
  echo Failed to create virtual environment.
  pause
  exit /b 1
)

echo [3/4] Installing dependencies...
call .venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 (
  echo Failed to upgrade pip.
  pause
  exit /b 1
)
call .venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (
  echo Dependency installation failed. Check your internet connection and Python version.
  pause
  exit /b 1
)
if not exist .env copy .env.example .env >nul

echo [4/4] Starting LearnAI X...
echo Open http://127.0.0.1:8000 in your browser.
echo Press CTRL+C to stop the server.
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
pause
