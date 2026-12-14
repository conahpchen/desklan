@echo off
setlocal
cd /d "%~dp0"
set "DESK_HOME=%CD%\.desk-lab"
set "DESK_MODEL="
if not exist ".venv\Scripts\python.exe" (
 py -3.12 -m venv .venv || goto fail
)
.venv\Scripts\python.exe -c "import server,uvicorn" 2>nul || .venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
.venv\Scripts\python.exe lab.py keys || goto fail
.venv\Scripts\python.exe launch.py
if errorlevel 1 goto fail
exit /b
:fail
echo Check Python 3.12, Internet connection and ports 18741 / 18742.
pause
