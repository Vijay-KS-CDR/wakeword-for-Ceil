@echo off
setlocal

cd /d "%~dp0"

:: Check if virtual environment exists
if not exist "venv\Scripts\python.exe" (
    echo =======================================================
    echo  ERROR: Virtual environment not found!
    echo =======================================================
    echo  Please run setup.bat first to set up the environment.
    echo =======================================================
    pause
    exit /b 1
)

:: Check if ONNX model exists
if not exist "models\okay_ceil.onnx" (
    echo =======================================================
    echo  ERROR: Wake-word model not found!
    echo =======================================================
    echo  Expected file: models\okay_ceil.onnx
    echo.
    echo  Please place your trained ONNX model at:
    echo.
    echo    models\okay_ceil.onnx
    echo =======================================================
    pause
    exit /b 1
)

:: Activate venv and run main.py with passed arguments
call venv\Scripts\activate.bat
python src\main.py %*

if %errorlevel% neq 0 (
    echo.
    echo Application stopped with exit code %errorlevel%.
    pause
)
