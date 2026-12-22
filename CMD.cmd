@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist "HYNOLAG-CMD.exe" (
  "HYNOLAG-CMD.exe"
  exit /b
)
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -X utf8 routes.py
) else (
  py -3 -X utf8 routes.py
)
pause
