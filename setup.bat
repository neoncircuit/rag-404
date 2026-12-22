@echo off
REM RAG-404 Quick Setup (Windows)
REM Usage: setup.bat

where python >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo Error: Python not found. Install Python 3.10+ from https://python.org
    exit /b 1
)

python apps\backend-py\scripts\setup.py --full %*
