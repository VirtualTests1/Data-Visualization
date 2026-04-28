@echo off
echo ========================================
echo Modern Data Visualization App
echo ========================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found! Please install Python first.
    echo Download from: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [INFO] Python found
python --version
echo.

REM Check if virtual environment exists
if not exist "venv" (
    echo [INFO] Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment
        pause
        exit /b 1
    )
)

REM Activate virtual environment
echo [INFO] Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo [INFO] Installing/updating dependencies...
pip install -r requirements.txt -q
if errorlevel 1 (
    echo [WARNING] Some dependencies may have issues, but continuing...
)

echo.
echo ========================================
echo Starting Application...
echo ========================================
echo.

REM Run the application
python calc.py

echo.
echo Application closed.
pause
