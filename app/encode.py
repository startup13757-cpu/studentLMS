# # # import os
# # # import cv2
# # # import numpy as np
# # # import mediapipe as mp
# # # from sklearn.preprocessing import Normalizer
# # # import pickle

# # # IMAGES_PATH = "Images"
# # # ENCODINGS_FILE = "Encodings.npy"
# # # NAMES_FILE = "Names.npy"

# # # mp_face = mp.solutions.face_recognition
# # # embedder = mp_face.FaceEmbedder(model_selection=1)  # balanced mode

# # # def generate_encodings():

# # #     embeddings = []
# # #     names = []

# # #     folders = os.listdir(IMAGES_PATH)

# # #     for folder in folders:
# # #         person_dir = os.path.join(IMAGES_PATH, folder)
# # #         if not os.path.isdir(person_dir):
# # #             continue

# # #         for img_name in os.listdir(person_dir):
# # #             img_path = os.path.join(person_dir, img_name)

# # #             image = cv2.imread(img_path)
# # #             if image is None:
# # #                 continue

# # #             rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
# # #             results = embedder.embed_face(rgb)

# # #             if results and results.embedding is not None:
# # #                 embeddings.append(results.embedding)
# # #                 names.append(folder)

# # #                 print(f"[OK] Encoded: {folder} - {img_name}")

# # #     embeddings = np.array(embeddings)
# # #     names = np.array(names)

# # #     np.save(ENCODINGS_FILE, embeddings)
# # #     np.save(NAMES_FILE, names)

# # #     print("\n=== Encoding Completed ===")
# # #     print(f"Total people encoded: {len(set(names))}")
# # #     print(f"Total images encoded: {len(names)}")

# # # if __name__ == "__main__":
# # #     generate_encodings()


























































# # import os
# # import cv2
# # import numpy as np
# # import onnxruntime as ort

# # IMAGES_PATH = "Images"
# # ENCODINGS_FILE = "Encodings.npy"
# # NAMES_FILE = "Names.npy"

# # # Load ArcFace ONNX model
# # session = ort.InferenceSession("models/arcface_r100.onnx", providers=['CPUExecutionProvider'])

# # def preprocess(img):
# #     img = cv2.resize(img, (112, 112))
# #     img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
# #     img = img.astype(np.float32) / 255.0
# #     img = np.transpose(img, (2, 0, 1))
# #     return np.expand_dims(img, axis=0)

# # def get_embedding(img):
# #     blob = preprocess(img)
# #     inputs = {session.get_inputs()[0].name: blob}
# #     pred = session.run(None, inputs)[0]
# #     emb = pred / np.linalg.norm(pred)
# #     return emb.flatten()

# # def generate_encodings():

# #     embeddings = []
# #     names = []

# #     for person in os.listdir(IMAGES_PATH):
# #         person_dir = os.path.join(IMAGES_PATH, person)
# #         if not os.path.isdir(person_dir):
# #             continue

# #         for img_name in os.listdir(person_dir):
# #             img_path = os.path.join(person_dir, img_name)
# #             img = cv2.imread(img_path)

# #             if img is None:
# #                 continue

# #             emb = get_embedding(img)

# #             embeddings.append(emb)
# #             names.append(person)

# #             print(f"[OK] Encoded: {person}/{img_name}")

# #     np.save(ENCODINGS_FILE, np.array(embeddings))
# #     np.save(NAMES_FILE, np.array(names))

# #     print("\n=== Encoding Completed ===")
# #     print(f"Total persons encoded: {len(set(names))}")
# #     print(f"Total images encoded: {len(names)}")

# # if __name__ == "__main__":
# #     generate_encodings()
























































# import cv2
# import os
# import numpy as np

# IMAGES_PATH = "Images"
# MODEL_FILE = "lbph_model.yml"
# LABELS_FILE = "labels.npy"

# def train_model():

#     recognizer = cv2.face.LBPHFaceRecognizer_create()
#     faces = []
#     labels = []
#     label_map = {}
#     label_id = 0

#     for person in os.listdir(IMAGES_PATH):
#         person_dir = os.path.join(IMAGES_PATH, person)
#         if not os.path.isdir(person_dir):
#             continue

#         label_map[label_id] = person

#         for img_name in os.listdir(person_dir):
#             img_path = os.path.join(person_dir, img_name)
#             img = cv2.imread(img_path, 0)

#             if img is None:
#                 continue

#             faces.append(img)
#             labels.append(label_id)

#         label_id += 1

#     recognizer.train(faces, np.array(labels))
#     recognizer.write(MODEL_FILE)
#     np.save(LABELS_FILE, label_map)

#     print("Training completed!")
#     print("Model saved as lbph_model.yml")

# if __name__ == "__main__":
#     train_model()































































































# app/encode.py
import cv2, os, numpy as np
from pathlib import Path

IMAGES_PATH = Path("Images")
MODEL_FILE = "lbph_model.yml"
LABELS_FILE = "labels.npy"

def train_lbph():
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    faces, labels = [], []
    label_map = {}
    id_ = 0
    for person in os.listdir(IMAGES_PATH):
        person_dir = IMAGES_PATH / person
        if not person_dir.is_dir(): continue
        label_map[id_] = person
        for img_name in os.listdir(person_dir):
            img_path = person_dir / img_name
            img = cv2.imread(str(img_path), 0)
            if img is None: continue
            # resize to consistent size
            img = cv2.resize(img, (200,200))
            faces.append(img)
            labels.append(id_)
        id_ += 1
    if len(faces) == 0:
        print("No faces found to train.")
        return
    recognizer.train(faces, np.array(labels))
    recognizer.write(MODEL_FILE)
    np.save(LABELS_FILE, label_map)
    print("Training complete. Saved:", MODEL_FILE)

if __name__ == "__main__":
    train_lbph()
