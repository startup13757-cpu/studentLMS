# app/utils.py
"""
Utility helpers for:
- Face preprocessing (grayscale, equalize)
- LBPH training & loading
- QR generation
- Barcode / QR scanning
- Simple GPS/IP fetch placeholder
"""

import cv2
import numpy as np
import qrcode
import os
from pathlib import Path
from datetime import datetime
from pyzbar import pyzbar

BASE_DIR = Path(__file__).resolve().parent.parent
FACE_DATA_DIR = BASE_DIR / "Images"
MODEL_PATH = BASE_DIR / "system_data/lbph_model.yml"

FACE_DATA_DIR.mkdir(exist_ok=True)
(MODEL_PATH.parent).mkdir(exist_ok=True)

CASCADE_PATH = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
face_cascade = cv2.CascadeClassifier(CASCADE_PATH)


# ---------------------------------------------------------
# FACE PREPROCESS
# ---------------------------------------------------------
def preprocess_face(img):
    """Return cleaned grayscale face image (LBPH compatible)."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.equalizeHist(gray)
    return gray


# ---------------------------------------------------------
# QR GENERATION
# ---------------------------------------------------------
def generate_qr(text, save_path):
    img = qrcode.make(text)
    img.save(save_path)
    return save_path


# ---------------------------------------------------------
# QR / BARCODE SCANNING
# ---------------------------------------------------------
def scan_qr_from_frame(frame):
    """Return: list of QR/barcode contents found in frame."""
    decoded = pyzbar.decode(frame)
    tokens = []
    for d in decoded:
        try:
            tokens.append(d.data.decode("utf-8"))
        except:
            pass
    return tokens


# ---------------------------------------------------------
# LBPH RECOGNIZER
# ---------------------------------------------------------
def load_lbph():
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    if MODEL_PATH.exists():
        recognizer.read(str(MODEL_PATH))
    return recognizer


def train_lbph():
    """Scan Images/ folder and train LBPH recognizer."""
    recognizer = cv2.face.LBPHFaceRecognizer_create()

    faces = []
    labels = []

    for folder in FACE_DATA_DIR.glob("*"):
        if not folder.is_dir():
            continue
        username = folder.name
        for img_path in folder.glob("*.jpg"):
            img = cv2.imread(str(img_path))
            if img is None:
                continue
            gray = preprocess_face(img)
            faces.append(gray)
            labels.append(hash(username) % 1000000000)

    if not faces:
        return False, "No face images found to train."

    recognizer.train(faces, np.array(labels))
    recognizer.write(str(MODEL_PATH))
    return True, "LBPH model trained."


def recognize_face(frame, threshold=60):
    """
    Return: (recognized_username or None, detected_face_rect)
    """
    gray = preprocess_face(frame)
    faces = face_cascade.detectMultiScale(gray, 1.3, 5)

    if len(faces) == 0:
        return None, None

    # Using first detected face
    (x, y, w, h) = faces[0]
    face_roi = gray[y:y+h, x:x+w]

    recognizer = load_lbph()
    label, confidence = recognizer.predict(face_roi)

    for folder in FACE_DATA_DIR.glob("*"):
        uname = folder.name
        if label == (hash(uname) % 1000000000):
            if confidence < threshold:
                return uname, (x, y, w, h)
    return None, (x, y, w, h)


# ---------------------------------------------------------
# GPS/IP PLACEHOLDER
# ---------------------------------------------------------
def get_ip():
    return "127.0.0.1"


def get_gps():
    return (None, None)
