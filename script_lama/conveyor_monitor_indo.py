import cv2
from ultralytics import YOLO
import winsound  # Khusus Windows buat bunyi BEEP
import os
from datetime import datetime
import time

# --- KONFIGURASI ---
# 1. Ganti ini dengan IP Webcam dari HP kamu (Lihat di Aplikasi IP Webcam)
# Contoh: http://192.168.1.5:8080/video
CAMERA_URL = "http://192.168.13.62:8080/video"

# 2. Path Model (Pastikan nama filenya benar)
MODEL_PATH = "best_sawit_ultimate_95.pt"

# 3. Kategori yang "DILARANG" (Memicu Alarm)
BAD_CLASSES = ["Mentah", "Busuk"]

# 4. Folder Bukti
EVIDENCE_FOLDER = "Bukti_Kecurangan"
if not os.path.exists(EVIDENCE_FOLDER):
    os.makedirs(EVIDENCE_FOLDER)

# --- SETUP ---
print("🚀 Memuat Model AI...")
model = YOLO(MODEL_PATH)
print(f"📡 Menghubungkan ke Kamera: {CAMERA_URL}")

# Coba buka kamera
cap = cv2.VideoCapture(CAMERA_URL)

# Setup font & warna
FONT = cv2.FONT_HERSHEY_SIMPLEX
COLOR_RED = (0, 0, 255)
COLOR_GREEN = (0, 255, 0)

# Variabel buat delay screenshot
last_screenshot_time = 0
screenshot_delay = 1.0  # Jeda minimal antar foto (detik)

while True:
    ret, frame = cap.read()
    if not ret:
        print("⚠️ Gagal membaca frame (Cek koneksi HP/IP Webcam!)")
        time.sleep(2)
        cap = cv2.VideoCapture(CAMERA_URL)  # Reconnect
        continue

    # Resize frame biar ringan di laptop
    frame = cv2.resize(frame, (1020, 600))

    # --- 1. DETEKSI AI ---
    results = model(frame, conf=0.45, verbose=False)
    result = results[0]

    count_segar = 0
    count_bad = 0
    detected_bad_labels = []

    # --- 2. GAMBAR KOTAK ---
    for box in result.boxes:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        cls_id = int(box.cls[0])
        label = model.names[cls_id]
        conf = float(box.conf[0])

        # Cek Kualitas
        if label in BAD_CLASSES:
            color = COLOR_RED
            count_bad += 1
            detected_bad_labels.append(label)
        else:
            color = COLOR_GREEN
            count_segar += 1

        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        cv2.putText(frame, f"{label} {conf:.2f}", (x1, y1 - 10), FONT, 0.6, color, 2)

    # --- 3. LOGIKA ALARM & BUKTI ---
    if count_bad > 0:
        cv2.putText(
            frame,
            f"PERINGATAN! {','.join(detected_bad_labels)}",
            (50, 50),
            FONT,
            1,
            COLOR_RED,
            3,
        )

        # A. BUNYI BEEP (Windows Only)
        winsound.Beep(1000, 100)

        # B. AUTO SCREENSHOT
        current_time = time.time()
        if current_time - last_screenshot_time > screenshot_delay:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{EVIDENCE_FOLDER}/FRAUD_{timestamp}.jpg"
            cv2.imwrite(filename, frame)
            print(f"📸 BUKTI DISIMPAN: {filename}")
            last_screenshot_time = current_time

    # Info Counter
    cv2.putText(
        frame,
        f"Total: {count_segar + count_bad} | OK: {count_segar} | BAD: {count_bad}",
        (50, frame.shape[0] - 30),
        FONT,
        0.7,
        (255, 255, 255),
        2,
    )

    cv2.imshow("Sistem Monitoring Conveyor Sawit", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
