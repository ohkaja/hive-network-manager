@echo off
setlocal
cd /d "%~dp0"
set "INGRESS=0"
set "DEMO=0"
if /I "%~1"=="demo" set "DEMO=1"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv || goto error
)
if not exist ".venv\hive-installed-060" (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto error
  echo ok > .venv\hive-installed-060
)
echo HIF!E Manager - http://127.0.0.1:8099
start "" /b cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:8099/"
".venv\Scripts\python.exe" main.py
if errorlevel 1 goto error
exit /b
:error
echo Start fehlgeschlagen. Python 3.12 mit py-Launcher und Internetzugang pruefen.
pause
exit /b 1
