import cv2
from ultralytics import YOLO
import winsound
import os
from datetime import datetime
import time

# --- KONFIGURASI ---
CAMERA_URL = "http://192.168.13.107:8080/video"  # Ganti IP HP
MODEL_PATH = "D:/Work/Training AI/Proyek AI/Proyek_Sawit/assets/best_sawit_ultimate_95.pt"

# Naikkan threshold jadi 0.55 (55%) biar gak sembarang deteksi
CONF_THRESHOLD = 0.55

BAD_CLASSES = ["Immature", "Decayed", "OverRipe"]
EVIDENCE_FOLDER = "Bukti_Kecurangan"
if not os.path.exists(EVIDENCE_FOLDER):
    os.makedirs(EVIDENCE_FOLDER)

print("🚀 Memuat Model AI...")
model = YOLO(MODEL_PATH)
cap = cv2.VideoCapture(CAMERA_URL)
FONT = cv2.FONT_HERSHEY_SIMPLEX

last_screenshot_time = 0
screenshot_delay = 2.0

while True:
    ret, frame = cap.read()
    if not ret:
        print("⚠️ Reconnecting...")
        time.sleep(2)
        cap = cv2.VideoCapture(CAMERA_URL)
        continue

    frame = cv2.resize(frame, (1020, 600))
    h, w, _ = frame.shape

    # --- FITUR BARU: ZONA FOKUS (ROI) ---
    # Kita buat kotak area conveyor di tengah layar
    # Koordinat: (x_awal, y_awal, x_akhir, y_akhir)
    roi_x1, roi_y1 = int(w * 0.2), int(h * 0.1)  # 20% dari kiri, 10% dari atas
    roi_x2, roi_y2 = int(w * 0.8), int(h * 0.9)  # 80% dari kiri, 90% dari atas

    # Gambar Garis Batas Area Conveyor (Warna Biru)
    cv2.rectangle(frame, (roi_x1, roi_y1), (roi_x2, roi_y2), (255, 0, 0), 2)
    cv2.putText(
        frame, "AREA SCAN CONVEYOR", (roi_x1, roi_y1 - 10), FONT, 0.6, (255, 0, 0), 2
    )

    # --- 1. DETEKSI AI ---
    results = model(frame, conf=CONF_THRESHOLD, verbose=False)

    count_segar = 0
    count_bad = 0
    detected_bad_labels = []

    for box in results[0].boxes:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        cls_idx = int(box.cls[0])
        conf = float(box.conf[0])
        label_inggris = model.names[cls_idx]

        # Hitung titik tengah objek
        center_x = (x1 + x2) // 2
        center_y = (y1 + y2) // 2

        # --- FILTER LOGIC: CUMA PROSES KALAU DI DALAM KOTAK BIRU ---
        if not (roi_x1 < center_x < roi_x2 and roi_y1 < center_y < roi_y2):
            # Kalau di luar kotak biru, gambar kotak tipis aja (abu-abu) dan skip
            cv2.rectangle(frame, (x1, y1), (x2, y2), (100, 100, 100), 1)
            continue
        # -----------------------------------------------------------

        # Translate & Warna (Kearifan Lokal)
        label_tampil = label_inggris
        color = (255, 255, 255)

        if label_inggris == "Immature":
            label_tampil = f"MENTAH ({conf*100:.0f}%)"
            color = (0, 0, 255)
        elif label_inggris == "PartiallyRipe":
            label_tampil = f"MENGKAL ({conf*100:.0f}%)"
            color = (0, 165, 255)
        elif label_inggris == "FullyRipe":
            label_tampil = f"ASAK ({conf*100:.0f}%)"
            color = (0, 255, 0)
        elif label_inggris == "OverRipe":
            label_tampil = f"KEMATENGAN ({conf*100:.0f}%)"
            color = (0, 69, 255)
        elif label_inggris == "Decayed":
            label_tampil = f"BUSUK ({conf*100:.0f}%)"
            color = (128, 128, 128)

        # Counter & Alarm Trigger
        if label_inggris in BAD_CLASSES:
            count_bad += 1
            detected_bad_labels.append(label_tampil.split(" ")[0])
        else:
            count_segar += 1

        # Gambar Kotak Hasil
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)
        (tw, th), _ = cv2.getTextSize(label_tampil, FONT, 0.6, 2)
        cv2.rectangle(frame, (x1, y1 - 25), (x1 + tw, y1), color, -1)
        cv2.putText(frame, label_tampil, (x1, y1 - 5), FONT, 0.6, (255, 255, 255), 2)

    # --- ALARM & BUKTI ---
    if count_bad > 0:
        pesan_bahaya = f"AWAS! AYA NU {','.join(set(detected_bad_labels))}"
        cv2.putText(frame, pesan_bahaya, (50, 50), FONT, 1, (0, 0, 255), 3)
        winsound.Beep(1500, 150)

        current_time = time.time()
        if current_time - last_screenshot_time > screenshot_delay:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{EVIDENCE_FOLDER}/BUKTI_{timestamp}.jpg"
            cv2.imwrite(filename, frame)
            print(f"📸 BUKTI DISIMPAN: {filename}")
            last_screenshot_time = current_time

    status_text = (
        f"Total: {count_segar + count_bad} | SAE: {count_segar} | AWON: {count_bad}"
    )
    cv2.putText(
        frame, status_text, (20, frame.shape[0] - 20), FONT, 0.7, (255, 255, 255), 2
    )

    cv2.imshow("Monitoring Sawit (Zona Fokus)", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
