@echo off
cd /d "%~dp0"
echo Starting Fighting Mini Game...
".venv\Scripts\python.exe" main.py
if errorlevel 1 (
  echo.
  echo Game exited with an error. Please capture the message above.
  pause
)
