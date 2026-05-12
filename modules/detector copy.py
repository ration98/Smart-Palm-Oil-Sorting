from ultralytics import YOLO
import cv2
import winsound
import os
import time
from datetime import datetime

# --- SETUP VARIABEL GLOBAL (UTK ALARM) ---
last_screenshot_time = 0
screenshot_delay = 2.0  # Jeda ambil foto (detik)

# Pastikan folder bukti ada
EVIDENCE_FOLDER = "Bukti_Kecurangan"
if not os.path.exists(EVIDENCE_FOLDER):
    os.makedirs(EVIDENCE_FOLDER)


def load_yolo_model(model_path):
    return YOLO(model_path)


# ==========================================
# FUNGSI 1: KHUSUS MODE UPLOAD (VISUALISASI SIMPEL)
# ==========================================
def draw_boxes(frame, results, model_names):
    for box in results[0].boxes:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        cls_idx = int(box.cls[0])
        conf = float(box.conf[0])
        label_inggris = model_names[cls_idx]

        # Logika Warna Standar
        color = (255, 255, 255)
        label_tampil = label_inggris

        if label_inggris == "Immature":
            label_tampil = f"MENTAH ({conf*100:.0f}%)"
            color = (0, 0, 255)  # Merah
        elif label_inggris == "PartiallyRipe":
            label_tampil = f"MENGKAL ({conf*100:.0f}%)"
            color = (0, 165, 255)  # Oranye
        elif label_inggris == "FullyRipe":
            label_tampil = f"ASAK ({conf*100:.0f}%)"
            color = (0, 255, 0)  # Hijau
        elif label_inggris == "OverRipe":
            label_tampil = f"KEMATENGAN ({conf*100:.0f}%)"
            color = (0, 69, 255)  # Oranye Gelap
        elif label_inggris == "Decayed":
            label_tampil = f"BUSUK ({conf*100:.0f}%)"
            color = (128, 128, 128)  # Abu

        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)
        cv2.putText(
            frame,
            label_tampil,
            (x1, y1 - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2,
        )

    return frame


# ==========================================
# FUNGSI 2: KHUSUS CCTV (ALARM + STRICT LOGIC + ROI)
# ==========================================
def draw_interface_and_count(frame, results, model_names):
    global last_screenshot_time
    h, w, _ = frame.shape

    # --- ROI (ZONA FOKUS) ---
    roi_x1, roi_y1 = int(w * 0.2), int(h * 0.1)
    roi_x2, roi_y2 = int(w * 0.8), int(h * 0.9)
    cv2.rectangle(frame, (roi_x1, roi_y1), (roi_x2, roi_y2), (255, 0, 0), 2)
    cv2.putText(
        frame,
        "AREA SCAN CONVEYOR",
        (roi_x1, roi_y1 - 10),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 0, 0),
        2,
    )

    # --- LOGIKA STRICT (KETAT) ---
    count_segar = 0
    count_bad = 0

    # DAFTAR HITAM (Semua ini bikin alarm bunyi)
    # 1. Immature (Mentah)
    # 2. Decayed (Busuk)
    # 3. OverRipe (Kematengan -> Asam Tinggi)
    # 4. PartiallyRipe (Mengkal -> Minyak Sedikit)
    bad_labels = ["Immature", "Decayed", "OverRipe", "PartiallyRipe"]

    detected_bad_types = []

    for box in results[0].boxes:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        cls_idx = int(box.cls[0])
        conf = float(box.conf[0])
        label_inggris = model_names[cls_idx]

        center_x = (x1 + x2) // 2
        center_y = (y1 + y2) // 2

        # Cek Filter ROI
        if not (roi_x1 < center_x < roi_x2 and roi_y1 < center_y < roi_y2):
            cv2.rectangle(frame, (x1, y1), (x2, y2), (100, 100, 100), 1)
            continue

        # Logika Warna
        color = (255, 255, 255)
        label_tampil = label_inggris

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

        # Hitung Counter
        if label_inggris in bad_labels:
            count_bad += 1
            detected_bad_types.append(label_tampil.split(" ")[0])
        else:
            count_segar += 1

        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)
        cv2.putText(
            frame,
            label_tampil,
            (x1, y1 - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2,
        )

    # --- ALARM & BUKTI ---
    if count_bad > 0:
        jenis_pelanggaran = ",".join(set(detected_bad_types))
        pesan_bahaya = f"AWAS! ADA {jenis_pelanggaran}!"
        cv2.putText(
            frame, pesan_bahaya, (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3
        )

        try:
            winsound.Beep(1500, 100)
        except:
            pass

        current_time = time.time()
        if current_time - last_screenshot_time > screenshot_delay:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{EVIDENCE_FOLDER}/BUKTI_{timestamp}.jpg"
            cv2.imwrite(filename, frame)
            print(f"📸 CEKREK! Bukti disimpan: {filename}")
            last_screenshot_time = current_time

    status_text = (
        f"Total: {count_segar + count_bad} | SAE: {count_segar} | AWON: {count_bad}"
    )
    cv2.rectangle(frame, (0, h - 40), (w, h), (0, 0, 0), -1)
    cv2.putText(
        frame,
        status_text,
        (20, h - 10),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 255, 255),
        2,
    )

    return frame
