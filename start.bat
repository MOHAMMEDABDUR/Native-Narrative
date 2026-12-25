@echo off
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Install Python 3.12 with: winget install Python.Python.3.12
    pause
    exit /b 1
)

if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)

call .venv\Scripts\activate.bat
echo Installing dependencies...
pip install -r requirements.txt

if not exist ".env" (
    copy ".env.example" ".env" >nul
    echo Created .env from .env.example
)

echo Starting Native Narrative at http://localhost:3000
python app.py
pause
