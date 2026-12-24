@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.13 -m venv .venv || goto fail
)
if not exist ".local\ready" (
  .venv\Scripts\python.exe -m pip install -r backend\requirements.txt || goto fail
  .venv\Scripts\python.exe -m backend.model || goto fail
  call npm.cmd --prefix frontend ci || goto fail
  call npm.cmd --prefix frontend run build || goto fail
  echo ok>.local\ready
)
.venv\Scripts\python.exe launch.py
if errorlevel 1 goto fail
exit /b
:fail
echo Setup or startup failed. See README.md.
pause
exit /b 1
