@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "OMP_NUM_THREADS=1"
set "OPENBLAS_NUM_THREADS=1"
set "DBT_SEND_ANONYMOUS_USAGE_STATS=false"
if /i "%~1"=="setup" (
  powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0bootstrap.ps1"
  exit /b
)
if not exist ".venv\Scripts\python.exe" (
  echo Run ds.cmd setup first.
  exit /b 1
)
".venv\Scripts\python.exe" -m studio %*
exit /b %errorlevel%
