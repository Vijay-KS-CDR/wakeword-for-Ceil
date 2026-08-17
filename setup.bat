@echo off
setlocal enabledelayedexpansion

cd /d "%~dp0"

echo ========================================
echo   Okay Ceil - ViolaWake Setup
echo ========================================

:: Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not added to your system PATH.
    echo Please install Python 3.9+ from https://www.python.org and ensure "Add python.exe to PATH" is checked.
    pause
    exit /b 1
)

for /f "tokens=*" %%i in ('python --version') do set PYTHON_VER=%%i
echo Detected: %PYTHON_VER%

:: Create Virtual Environment if it does not exist
if not exist "venv\Scripts\python.exe" (
    echo.
    echo Creating virtual environment...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
    echo Virtual environment created successfully.
) else (
    echo Virtual environment already exists.
)

:: Activate Virtual Environment
echo.
echo Activating virtual environment...
call venv\Scripts\activate.bat

:: Upgrade pip
echo.
echo Upgrading pip...
python -m pip install --upgrade pip

:: Install dependencies from requirements.txt
echo.
echo Installing ViolaWake SDK and project dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Failed to install required packages.
    pause
    exit /b 1
)

:: Verify ViolaWake SDK Import
echo.
echo Verifying ViolaWake SDK installation...
python -c "import violawake_sdk; print('ViolaWake SDK version:', violawake_sdk.__version__)" >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] ViolaWake SDK import failed.
    pause
    exit /b 1
)

:: Ensure models directory exists
if not exist "models" (
    mkdir models
)

echo.
echo ========================================
echo  ViolaWake Installation Complete
echo ========================================
echo.
echo Virtual environment: OK
echo ViolaWake SDK: OK
echo Python: OK
echo.
echo Next:
echo Place your trained model file here:
echo.
echo   models\okay_ceil.onnx
echo.
echo Then run:
echo.
echo   run.bat
echo.
echo ========================================

pause
