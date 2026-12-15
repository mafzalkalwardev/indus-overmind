@echo off
cd /d "%~dp0"
where git >nul || (echo Install Git for Windows first & pause & exit /b 1)
where py >nul && (py -3 desktop.py) || python desktop.py
if errorlevel 1 pause
