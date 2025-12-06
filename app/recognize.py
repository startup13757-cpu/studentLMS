# app/recognize.py

import cv2
import os
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path

from app.utils import (
    preprocess_face,
    recognize_face,
    train_lbph,
    generate_qr,
    scan_qr_from_frame,
)

BASE_DIR = Path(__file__).resolve().parent.parent
FACE_DIR = BASE_DIR / "Images"
ATTENDANCE_FILE = BASE_DIR / "system_data/attendance.csv"
LEAVE_FILE = BASE_DIR / "system_data/leaves.csv"
GATEPASS_DIR = BASE_DIR / "system_data/gatepass"

FACE_DIR.mkdir(exist_ok=True)
(ATTENDANCE_FILE.parent).mkdir(exist_ok=True)
GATEPASS_DIR.mkdir(exist_ok=True)


# ---------------------------------------------------------
# Helper: ensure attendance CSV exists
# ---------------------------------------------------------
def ensure_attendance_file():
    if not ATTENDANCE_FILE.exists():
        df = pd.DataFrame(columns=[
            "username",
            "date",
            "time",
            "status",
            "mode",
            "location_ip",
        ])
        df.to_csv(ATTENDANCE_FILE, index=False)


def ensure_leave_file():
    if not LEAVE_FILE.exists():
        df = pd.DataFrame(columns=[
            "username",
            "from_date",
            "to_date",
            "reason",
            "status",
            "medical_proof",
        ])
        df.to_csv(LEAVE_FILE, index=False)


# ---------------------------------------------------------
# ADD FACE IMAGES
# ---------------------------------------------------------
def capture_face_images(username, num_images=50):
    user_folder = FACE_DIR / username
    user_folder.mkdir(exist_ok=True)

    cam = cv2.VideoCapture(0)
    count = 0

    while count < num_images:
        ret, frame = cam.read()
        if not ret:
            break

        gray = preprocess_face(frame)

        faces = cv2.CascadeClassifier(cv2.data.haarcascades +
                                      "haarcascade_frontalface_default.xml") \
            .detectMultiScale(gray, 1.3, 5)

        for (x, y, w, h) in faces:
            face_img = frame[y:y+h, x:x+w]
            face_path = user_folder / f"{username}_{count}.jpg"
            cv2.imwrite(str(face_path), face_img)
            count += 1

        cv2.imshow("Capturing Faces", frame)
        if cv2.waitKey(1) == ord('q'):
            break

    cam.release()
    cv2.destroyAllWindows()
    return f"Captured {count} images for {username}."


# ---------------------------------------------------------
# MARK ATTENDANCE
# ---------------------------------------------------------
def mark_attendance(username, mode, ip_addr="127.0.0.1"):
    ensure_attendance_file()

    now = datetime.now()
    df = pd.read_csv(ATTENDANCE_FILE)

    # Prevent double-marking for same day
    today_entries = df[
        (df["username"] == username) &
        (df["date"] == now.strftime("%Y-%m-%d"))
    ]

    if not today_entries.empty:
        return f"Attendance already marked today for {username}."

    new_row = {
        "username": username,
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "status": "Present",
        "mode": mode,
        "location_ip": ip_addr,
    }
    df.loc[len(df)] = new_row
    df.to_csv(ATTENDANCE_FILE, index=False)

    return f"Attendance marked for {username}."


# ---------------------------------------------------------
# CHECK IF USER HAS APPROVED LEAVE TODAY
# ---------------------------------------------------------
def is_user_on_approved_leave(username):
    ensure_leave_file()
    df = pd.read_csv(LEAVE_FILE)
    df["from_date"] = pd.to_datetime(df["from_date"])
    df["to_date"] = pd.to_datetime(df["to_date"])

    today = pd.Timestamp(datetime.now().date())

    user_leave = df[
        (df["username"] == username) &
        (df["status"] == "approved") &
        (df["from_date"] <= today) &
        (df["to_date"] >= today)
    ]

    return not user_leave.empty


# ---------------------------------------------------------
# GATE PASS: GENERATE QR
# ---------------------------------------------------------
def generate_gatepass(username):
    now = datetime.now().strftime("%Y%m%d_%H%M%S")
    token = f"{username}|OUT|{now}"
    file_path = GATEPASS_DIR / f"{username}_{now}.png"

    generate_qr(token, file_path)
    return file_path


# ---------------------------------------------------------
# GATE PASS: SCAN QR
# ---------------------------------------------------------
def validate_gatepass(frame):
    tokens = scan_qr_from_frame(frame)
    if not tokens:
        return None, "No QR detected."

    data = tokens[0].split("|")
    if len(data) != 3:
        return None, "Invalid QR format."

    username, mode, ts = data

    if mode != "OUT":
        return None, "Invalid gate-pass type."

    return username, "Gate-pass valid."


# ---------------------------------------------------------
# MAIN FACE RECOGNITION LOOP
# ---------------------------------------------------------
def start_recognition(mode="FACE", ip_addr="127.0.0.1"):
    cam = cv2.VideoCapture(0)

    recognized_user = None

    while True:
        ret, frame = cam.read()
        if not ret:
            break

        if mode == "FACE":
            username, rect = recognize_face(frame)

            if username:
                if is_user_on_approved_leave(username):
                    recognized_user = f"{username} (On Leave – Auto Present)"
                    mark_attendance(username, "Medical Leave Auto")
                else:
                    recognized_user = username
                    mark_attendance(username, "Face Recognition")

                break

        elif mode == "QR":
            tokens = scan_qr_from_frame(frame)
            if tokens:
                username = tokens[0]
                recognized_user = username
                mark_attendance(username, "QR Scan")
                break

        cv2.imshow("Recognizing...", frame)
        if cv2.waitKey(1) == ord('q'):
            break

    cam.release()
    cv2.destroyAllWindows()

    return recognized_user
