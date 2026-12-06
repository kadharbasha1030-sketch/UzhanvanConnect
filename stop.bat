@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo Stopping UzhavanConnect server...

if exist ".uzhavanconnect.pid" (
    set /p TARGET_PID=<".uzhavanconnect.pid"
    if not "!TARGET_PID!"=="" (
        taskkill /PID !TARGET_PID! /T /F >nul 2>nul
        if !errorlevel!==0 (
            echo Stopped UzhavanConnect server (PID !TARGET_PID!).
        )
    )
    del /Q ".uzhavanconnect.pid" >nul 2>nul
) else (
    powershell -NoProfile -Command "$procs = Get-CimInstance Win32_Process | Where-Object { ($_.ExecutablePath -eq '%~dp0.venv\Scripts\python.exe') -or ($_.CommandLine -like '*%~dp0*run.py*') }; foreach ($pr in $procs) { Stop-Process -Id $pr.ProcessId -Force -ErrorAction SilentlyContinue; Write-Host ('Stopped PID ' + $pr.ProcessId) }"
)

echo Done.
endlocal
