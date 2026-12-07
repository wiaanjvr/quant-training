@echo off
rem One-off setup on Windows: backend environment, the sandbox interpreter with its controlled library set,
rem and the client. The counterpart of setup.sh. Plain batch on purpose: managed Windows machines often
rem require signed PowerShell scripts and do not let a command line flag override that.
setlocal
cd /d "%~dp0"

where uv >nul 2>nul
if errorlevel 1 (
    echo uv is required. Install it with:  winget install --id=astral-sh.uv -e
    echo or see https://docs.astral.sh/uv/
    exit /b 1
)
where npm.cmd >nul 2>nul
if errorlevel 1 (
    echo Node.js 20 or later with npm is required. Install it with:  winget install OpenJS.NodeJS.LTS
    exit /b 1
)
rem Use the Windows certificate store, which is what managed laptops behind a proxy need.
if not defined UV_NATIVE_TLS set UV_NATIVE_TLS=1

set SANDBOX_PYTHON=backend\sandbox\.venv\Scripts\python.exe

echo == Backend environment
pushd backend
uv sync --python 3.12
if errorlevel 1 (popd & goto :failed)
popd

echo == Sandbox interpreter: the libraries player code may import
if not exist %SANDBOX_PYTHON% (
    uv venv backend\sandbox\.venv --python 3.12
    if errorlevel 1 goto :failed
)
uv pip install --python %SANDBOX_PYTHON% -r backend\sandbox\requirements.txt
if errorlevel 1 goto :failed

rem Player code runs with -B (no bytecode writes), so compile the libraries once now. Antivirus makes this
rem slow on some machines; it is what keeps every later run from recompiling them.
echo Compiling the sandbox libraries, which can take a few minutes
%SANDBOX_PYTHON% -m compileall -q -j 0 backend\sandbox\.venv\Lib >nul 2>nul

rem Optional: the container executor, used with QUANTUM_EXECUTOR=docker. Not needed to play.
where docker >nul 2>nul
if not errorlevel 1 (
    docker info >nul 2>nul
    if not errorlevel 1 (
        echo == M5 Docker sandbox, optional
        docker build -q -t quantum-m5-sandbox:latest backend\sandbox >nul 2>nul
    )
)

echo == Client
pushd frontend
call npm install
if errorlevel 1 (popd & goto :failed)
popd

echo.
echo Done. Run dev.cmd and open http://localhost:5173
echo Tip: if the first run of a lesson is slow, exclude backend\sandbox\.venv from real-time antivirus scanning.
exit /b 0

:failed
echo.
echo Setup failed. If the error mentions certificates or a proxy, set UV_NATIVE_TLS=1 and run it again.
exit /b 1
