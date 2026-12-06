@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ============================================================
echo   Starting UzhavanConnect Server
echo ============================================================

if not exist ".env" (
    if exist ".env.example" (
        copy /Y ".env.example" ".env" >nul
        echo Created default .env from .env.example.
    )
)

set "PY_EXE="
if exist ".venv\Scripts\python.exe" (
    set "PY_EXE=%~dp0.venv\Scripts\python.exe"
) else (
    python -c "import sys" >nul 2>nul
    if %errorlevel%==0 (
        set "PY_EXE=python"
    ) else (
        py -3 -c "import sys" >nul 2>nul
        if %errorlevel%==0 set "PY_EXE=py"
    )
)

if "%PY_EXE%"=="" (
    echo [ERROR] Python environment not found. Run install.bat first.
    exit /b 1
)

set "PORT=8000"
set "HOST=127.0.0.1"
for /f "usebackq eol=# tokens=1,* delims==" %%A in (".env") do (
    if /i "%%A"=="PORT" if not "%%B"=="" set "PORT=%%B"
    if /i "%%A"=="HOST" if not "%%B"=="" set "HOST=%%B"
)
if "%HOST%"=="0.0.0.0" set "BROWSER_HOST=127.0.0.1"
if not "%HOST%"=="0.0.0.0" set "BROWSER_HOST=%HOST%"
set "APP_URL=http://%BROWSER_HOST%:%PORT%"

if exist ".uzhavanconnect.pid" (
    set /p OLD_PID=<".uzhavanconnect.pid"
    tasklist /FI "PID eq !OLD_PID!" 2>nul | find "!OLD_PID!" >nul
    if !errorlevel!==0 (
        echo UzhavanConnect appears to be running already (PID !OLD_PID!).
        echo Opening %APP_URL% ...
        start "" "%APP_URL%"
        exit /b 0
    ) else (
        del /Q ".uzhavanconnect.pid" >nul 2>nul
    )
)

echo Starting FastAPI + Uvicorn in background at %APP_URL% ...
powershell -NoProfile -Command "$p = Start-Process -FilePath '%PY_EXE%' -ArgumentList 'run.py' -WorkingDirectory '%~dp0' -WindowStyle Minimized -PassThru; Set-Content -Path '.uzhavanconnect.pid' -Value $p.Id"

echo Waiting for backend health check (%APP_URL%/api/health) ...
powershell -NoProfile -Command "$ok = $false; for ($i = 0; $i -lt 40; $i++) { try { $r = Invoke-WebRequest -UseBasicParsing -Uri '%APP_URL%/api/health' -TimeoutSec 2; if ($r.StatusCode -eq 200) { $ok = $true; break } } catch {}; Start-Sleep -Milliseconds 300 }; if (-not $ok) { Write-Error 'Server did not respond on /api/health within timeout.'; exit 1 }"
if errorlevel 1 (
    echo [ERROR] Server failed to start. Try running "%PY_EXE%" run.py directly to view console logs.
    exit /b 1
)

echo UzhavanConnect is live at %APP_URL%
start "" "%APP_URL%"
echo Use stop.bat to shut down the server.
endlocal
