# import cv2
# import sys
# import os

# name = sys.argv[1]

# SAVE_DIR = f"Images/{name}"

# os.makedirs(SAVE_DIR, exist_ok=True)

# cap = cv2.VideoCapture(0)

# count = 0

# print("Press 's' to save image, 'q' to quit.")

# while True:
#     ret, frame = cap.read()
#     if not ret:
#         continue

#     cv2.imshow("Register Face", frame)

#     key = cv2.waitKey(1)

#     if key == ord('s'):
#         path = f"{SAVE_DIR}/{count}.jpg"
#         cv2.imwrite(path, frame)
#         print(f"Saved: {path}")
#         count += 1

#     if key == ord('q'):
#         break

# cap.release()
# cv2.destroyAllWindows()








































































import cv2
import sys
import os
import time

name = sys.argv[1]
SAVE_DIR = f"Images/{name}"

os.makedirs(SAVE_DIR, exist_ok=True)

cap = cv2.VideoCapture(0)

# Load OpenCV Haar Cascade
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

print("📸 Capturing 20 face images automatically...")
print("➡ Look into the camera")
print("➡ Turn left, right, up, down while capturing")
print("➡ Images with no face will be skipped")

count = 0
TARGET_IMAGES = 20

while True:
    ret, frame = cap.read()
    if not ret:
        continue

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # Detect faces
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.2, minNeighbors=5)

    for (x, y, w, h) in faces:
        face_img = frame[y:y+h, x:x+w]

        # Draw rectangle
        cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)

        # Save cropped face
        img_path = f"{SAVE_DIR}/{count}.jpg"
        cv2.imwrite(img_path, face_img)
        print(f"Saved: {img_path}")

        count += 1
        time.sleep(0.2)   # small delay for better variety

        if count >= TARGET_IMAGES:
            print("✔ Face capture completed!")
            cap.release()
            cv2.destroyAllWindows()
            sys.exit(0)

    cv2.imshow("Capturing Faces - Keep Moving Your Face", frame)

    if cv2.waitKey(1) == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
