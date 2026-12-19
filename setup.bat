@echo off
cd /d "%~dp0"
set PY=python
where py >nul 2>nul && set PY=py -3
%PY% --version || (echo Python 3.10+ is required: https://www.python.org/downloads/ & pause & exit /b 1)
%PY% -m venv .venv || (pause & exit /b 1)
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt || (pause & exit /b 1)
echo.
echo Running tests...
".venv\Scripts\python.exe" -m unittest discover -s tests
echo.
echo Setup complete. Start PawPilot with run.bat
pause
