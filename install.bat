@echo off
set "VENV_NAME=venv"
set "WHEEL_DIR=wheels"

:: 1. Create the virtual environment if it doesn't exist
if not exist "%VENV_NAME%" (
    echo Creating virtual environment...
    python -m venv %VENV_NAME%
)

:: 2. Activate the environment
call %VENV_NAME%\Scripts\activate.bat

:: 3. Upgrade pip
python -m pip install --upgrade pip

:: 4. Install from local wheels instead of internet
if exist "requirements.txt" (
    echo Installing from local wheels...
    pip install --no-index --find-links=%WHEEL_DIR% -r requirements.txt
)

echo Setup complete. Virtual environment "%VENV_NAME%" is ready.
pause