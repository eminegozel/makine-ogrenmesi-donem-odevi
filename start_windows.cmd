@echo off
setlocal
cd /d "%~dp0"
set OMP_NUM_THREADS=2
set OPENBLAS_NUM_THREADS=2
set MKL_NUM_THREADS=2
if not exist ".venv\Scripts\python.exe" (
  echo Once setup_windows.cmd dosyasini calistirin.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m jupyterlab
pause

