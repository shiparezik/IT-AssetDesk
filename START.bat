@echo off
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (echo Zainstaluj Python 3.11+ z tkinter.& pause & exit /b 1)
python app.py --demo
if errorlevel 1 pause
