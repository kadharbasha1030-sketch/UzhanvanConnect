@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ============================================================
echo   UzhavanConnect - Portable Windows Dependency Installer
echo ============================================================
echo.

set "PY_CMD="
python -c "import sys" >nul 2>nul
if %errorlevel%==0 (
    set "PY_CMD=python"
) else (
    py -3 -c "import sys" >nul 2>nul
    if %errorlevel%==0 (
        set "PY_CMD=py -3"
    )
)

if "%PY_CMD%"=="" (
    echo [ERROR] Python 3.10+ was not found on PATH.
    echo Please install Python from https://www.python.org/downloads/ and check "Add Python to PATH".
    exit /b 1
)

echo Using Python:
%PY_CMD% --version
if errorlevel 1 exit /b 1

if not exist ".venv\Scripts\python.exe" (
    echo.
    echo Creating isolated virtual environment in .venv ...
    %PY_CMD% -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create .venv virtual environment.
        exit /b 1
    )
)

echo.
echo Upgrading pip and installing dependencies from requirements.txt ...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 exit /b 1

".venv\Scripts\pip.exe" install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install runtime packages from requirements.txt.
    exit /b 1
)

if not exist ".env" (
    if exist ".env.example" (
        copy /Y ".env.example" ".env" >nul
        echo Created default .env from .env.example.
    )
)

if not exist "uploads" mkdir "uploads"

echo.
echo Initializing SQLite database schema cleanly ...
".venv\Scripts\python.exe" -c "from backend.seed import seed_database; from backend.demo_store import ensure_demo_seeded; seed_database(force=False); ensure_demo_seeded(); print('Database initialized cleanly.')"
if errorlevel 1 (
    echo [ERROR] Database initialization failed.
    exit /b 1
)

echo.
echo ============================================================
echo   Installation complete! Run start.bat to launch UzhavanConnect.
echo ============================================================
endlocal
