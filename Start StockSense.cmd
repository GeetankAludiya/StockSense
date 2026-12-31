@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Install the project environment as described in README.md.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -B -m streamlit run app.py --server.headless=false
if errorlevel 1 pause
