@echo off
cd /d "%~dp0"
where git >nul || (echo Install Git for Windows first & pause & exit /b 1)
where py >nul
if errorlevel 1 (
    python desktop.py
) else (
    py -3 desktop.py
)
if errorlevel 1 pause
