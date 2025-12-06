@echo off
echo ==========================================
echo RESETTING FACE ATTENDANCE SYSTEM ENVIRONMENT
echo ==========================================

REM -----------------------------
REM Delete old venv
REM -----------------------------
echo Deleting old virtual environment...
rmdir /s /q venv 2>nul

REM -----------------------------
REM Create new venv
REM -----------------------------
echo Creating new venv...
python -m venv venv

REM Activate venv
echo Activating venv...
call venv\Scripts\activate

echo Updating pip...
python -m pip install --upgrade pip

echo Installing core packages...
pip install streamlit pandas numpy pillow

echo Installing correct OpenCV...
pip install opencv-contrib-python==4.7.0.68

echo Installing additional tools...
pip install qrcode pyzbar matplotlib scikit-learn

echo ==========================================
echo ✔ ENVIRONMENT RESET COMPLETE
echo ==========================================

echo Testing OpenCV...
python -c "import cv2; print('OpenCV version:', cv2.__version__); print('CascadeClassifier:', hasattr(cv2, 'CascadeClassifier')); print('LBPH:', hasattr(cv2, 'face'))"


echo ==========================================
echo ✔ DONE
echo ==========================================
pause
