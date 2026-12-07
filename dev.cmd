@echo off
rem Start the QUANTUM game server (:8765) and the client (:5173) on Windows. Ctrl+C stops both.
rem The counterpart of dev.sh. Set QUANTUM_DEBUG=1 first to add the developer tools to the pause menu.
setlocal
cd /d "%~dp0"

where uv >nul 2>nul
if errorlevel 1 (
    echo uv is required. Install it with:  winget install --id=astral-sh.uv -e
    exit /b 1
)
if not exist backend\sandbox\.venv\Scripts\python.exe goto :setup
if not exist frontend\node_modules goto :setup
goto :run

:setup
call "%~dp0setup.cmd"
if errorlevel 1 exit /b 1

:run
if not defined QUANTUM_DEBUG set QUANTUM_DEBUG=0
cd backend
uv run python ..\tools\dev.py
exit /b %ERRORLEVEL%
