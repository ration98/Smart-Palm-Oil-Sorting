import cv2
from ultralytics import YOLO
import winsound  # Khusus Windows buat bunyi BEEP
import os
from datetime import datetime
import time

# --- KONFIGURASI ---
# 1. Ganti IP Kamera HP (Cek di aplikasi IP Webcam)
CAMERA_URL = "http://192.168.13.62:8080/video"

# 2. Path Model
MODEL_PATH = "best_sawit_ultimate_95.pt"

# 3. Kategori yang "DILARANG" (Memicu Alarm & Screenshot)
# Gunakan nama asli dari Model (Bahasa Inggris)
BAD_CLASSES = ["Immature", "Decayed", "OverRipe"]

# 4. Folder Bukti
EVIDENCE_FOLDER = "Bukti_Kecurangan"
if not os.path.exists(EVIDENCE_FOLDER):
    os.makedirs(EVIDENCE_FOLDER)

# --- SETUP ---
print("🚀 Memuat Model AI...")
model = YOLO(MODEL_PATH)
print(f"📡 Menghubungkan ke Kamera: {CAMERA_URL}")

cap = cv2.VideoCapture(CAMERA_URL)

# Font Setup
FONT = cv2.FONT_HERSHEY_SIMPLEX

# Variabel Delay Screenshot
last_screenshot_time = 0
screenshot_delay = 2.0

while True:
    ret, frame = cap.read()
    if not ret:
        print("⚠️ Gagal baca kamera. Reconnecting...")
        time.sleep(2)
        cap = cv2.VideoCapture(CAMERA_URL)
        continue

    # Resize biar pas di layar laptop
    frame = cv2.resize(frame, (1020, 600))

    # --- 1. DETEKSI AI ---
    results = model(frame, conf=0.45, verbose=False)

    # Counter
    count_segar = 0
    count_bad = 0
    detected_bad_labels = []

    # --- 2. LOGIKA SUNDA & WARNA-WARNI ---
    # Kita pakai logika custom kamu disini
    for box in results[0].boxes:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        cls_idx = int(box.cls[0])
        conf = float(box.conf[0])
        label_inggris = model.names[cls_idx]

        # Default values
        label_tampil = label_inggris
        color = (255, 255, 255)  # Putih default

        # LOGIKA TERJEMAHAN & WARNA (Sesuai Request)
        if label_inggris == "Immature":
            label_tampil = f"MENTAH ({conf*100:.0f}%)"
            color = (0, 0, 255)  # Beureum (Merah)

        elif label_inggris == "PartiallyRipe":
            label_tampil = f"MENGKAL ({conf*100:.0f}%)"
            color = (0, 165, 255)  # Oranye

        elif label_inggris == "FullyRipe":
            label_tampil = f"ASAK ({conf*100:.0f}%)"
            color = (0, 255, 0)  # Hejo (Hijau)

        elif label_inggris == "OverRipe":
            label_tampil = f"KEMATENGAN ({conf*100:.0f}%)"
            color = (0, 69, 255)  # Oranye Poek

        elif label_inggris == "Decayed":
            label_tampil = f"BUSUK ({conf*100:.0f}%)"
            color = (128, 128, 128)  # Abu

        # Hitung Baik/Buruk untuk Alarm
        if label_inggris in BAD_CLASSES:
            count_bad += 1
            detected_bad_labels.append(
                label_tampil.split(" ")[0]
            )  # Ambil kata depannya aja
        else:
            count_segar += 1

        # --- GAMBAR KOTAK CANTIK ---
        # 1. Kotak Utama
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)

        # 2. Background Tulisan (Biar kebaca jelas)
        (w, h), _ = cv2.getTextSize(label_tampil, FONT, 0.6, 2)
        cv2.rectangle(
            frame, (x1, y1 - 25), (x1 + w, y1), color, -1
        )  # -1 artinya filled (isi penuh)

        # 3. Tulisan Label
        cv2.putText(frame, label_tampil, (x1, y1 - 5), FONT, 0.6, (255, 255, 255), 2)

    # --- 3. LOGIKA ALARM & BUKTI ---
    if count_bad > 0:
        # Tampilkan Status BAHAYA di Tengah Atas
        pesan_bahaya = f"AWAS! AYA NU {','.join(set(detected_bad_labels))}"  # Pake 'set' biar gak duplikat
        cv2.putText(frame, pesan_bahaya, (50, 50), FONT, 1, (0, 0, 255), 3)

        # A. BUNYI TIT-TIT (Windows)
        winsound.Beep(1500, 150)  # Nada lebih tinggi dikit biar panik

        # B. AUTO SCREENSHOT
        current_time = time.time()
        if current_time - last_screenshot_time > screenshot_delay:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{EVIDENCE_FOLDER}/BUKTI_{timestamp}.jpg"
            cv2.imwrite(filename, frame)
            print(f"📸 BUKTI DISIMPAN: {filename}")
            last_screenshot_time = current_time

    # Info Counter di Bawah
    status_text = (
        f"Total: {count_segar + count_bad} | SAE: {count_segar} | AWON: {count_bad}"
    )
    cv2.putText(
        frame, status_text, (20, frame.shape[0] - 20), FONT, 0.7, (255, 255, 255), 2
    )

    cv2.imshow("Monitoring Sawit (Edisi Sunda)", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
