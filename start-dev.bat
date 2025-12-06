@echo off
echo ===============================
echo Starting Face Attendance (DEV)
echo ===============================

echo Activating virtual environment...
call "%~dp0venv\Scripts\activate" || (
    echo [ERROR] Cannot find venv\Scripts\activate
    echo Create venv first using:
    echo python -m venv venv
    pause
    exit /b
)

echo Virtual environment activated.
echo Starting Streamlit...
streamlit run streamlit_app.py
pause
