@echo off
setlocal
cd /d "%~dp0"
set "PROJECT_PYTHON=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not exist "%PROJECT_PYTHON%" (
  echo Python 3.12 bulunamadi. README.md dosyasina bakin.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  "%PROJECT_PYTHON%" -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install --only-binary=:all: -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -X utf8 check_environment.py
if errorlevel 1 goto failed
echo Kurulum tamamlandi. start_windows.cmd ile acabilirsiniz.
pause
exit /b 0
:failed
echo Kurulum tamamlanamadi. Yukaridaki hatayi kontrol edin.
pause
exit /b 1

