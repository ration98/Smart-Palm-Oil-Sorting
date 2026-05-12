import streamlit as st
import cv2
import tempfile
import os
import numpy as np
from PIL import Image
import json

# --- IMPORT MODULES ---
from modules.detector import load_yolo_model, draw_boxes, draw_interface_and_count
from modules.reporter import create_pdf

# --- CONFIG ---
@st.cache_data
def load_config(_dummy=None):
    with open("config.json", "r") as f:
        return json.load(f)

config = load_config()
model_path = config["model_path"]
detection_params_upload = config["detection_params_upload"]
detection_params_cctv = config["detection_params_cctv"]
roi_config = config["roi"]
bad_labels_config = config["bad_labels"]
default_url = config["default_cctv_url"]

# --- SETUP HALAMAN ---
st.set_page_config(page_title="Sawit AI Pro", page_icon="🌴", layout="wide")

# --- STATE MANAGEMENT (MEMORI) ---
if "stats" not in st.session_state:
    st.session_state["stats"] = {
        "Mentah": 0,
        "Mengkal": 0,
        "Matang": 0,
        "Kematengan": 0,
        # "Busuk": 0  <-- DIHAPUS KARENA DATASET BARU GAK PUNYA
    }
if "pdf_bytes" not in st.session_state:
    st.session_state["pdf_bytes"] = None
if "processed" not in st.session_state:
    st.session_state["processed"] = False


# --- LOAD MODEL BARU ---
@st.cache_resource
def get_model():
    # Pastikan file model baru lu udah di folder assets!
    return load_yolo_model(model_path)


try:
    model = get_model()
except Exception as e:
    st.error(f"⚠️ Model error: {e}. Cek folder assets!")
    st.stop()

# --- SIDEBAR ---
st.sidebar.title("🎛️ Menu Aplikasi")
pilihan_mode = st.sidebar.selectbox(
    "Pilih Mode:", ["📂 Mode Upload Poto", "📡 Mode IP Webcam / CCTV"]
)
st.sidebar.info("Sawit AI - Dataset Baru v1.0")

# =========================================
# MODE 1: UPLOAD POTO
# =========================================
if pilihan_mode == "📂 Mode Upload Poto":
    st.title("📂 Upload & Deteksi")
    uploaded_files = st.file_uploader(
        "Pilih Gambar", type=["jpg", "png", "jpeg", "webp"], accept_multiple_files=True
    )

    if uploaded_files:
        if st.button("🚀 Mulai Proses Analisis"):
            # Reset Statistik (Tanpa Busuk)
            st.session_state["stats"] = {
                "Mentah": 0,
                "Mengkal": 0,
                "Matang": 0,
                "Kematengan": 0,
            }
            st.session_state["processed"] = False

            prog_bar = st.progress(0)

            for i, up_file in enumerate(uploaded_files):
                prog_bar.progress(
                    (i + 1) / len(uploaded_files), text=f"Memproses {up_file.name}..."
                )

                # 1. Simpan Temp
                with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as temp:
                    temp.write(up_file.read())
                    temp_path = temp.name

                # 2. Baca Gambar
                frame = cv2.imread(temp_path)

                # --- JURUS CLAHE (Biar Terang di Tumpukan) ---
                lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
                l, a, b = cv2.split(lab)
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                cl = clahe.apply(l)
                limg = cv2.merge((cl, a, b))
                frame_enhanced = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)

                # --- DETEKSI AI (Pake TTA + Augmentasi) ---
                # Pake frame_enhanced biar lebih jelas
                # conf=0.25 (Standar), iou=0.5 (Standar Tumpukan)
                results = model(
                    frame_enhanced, **detection_params_upload, verbose=False
                )

                # 3. HITUNG STATISTIK (MAPPING LABEL BARU)
                for box in results[0].boxes:
                    cls_idx = int(box.cls[0])
                    label_inggris = model.names[
                        cls_idx
                    ]  # unripe, underripe, ripe, overripe

                    if label_inggris == "unripe":
                        st.session_state["stats"]["Mentah"] += 1
                    elif label_inggris == "underripe":
                        st.session_state["stats"]["Mengkal"] += 1
                    elif label_inggris == "ripe":
                        st.session_state["stats"]["Matang"] += 1
                    elif label_inggris == "overripe":
                        st.session_state["stats"]["Kematengan"] += 1
                    # Gak ada else Decayed lagi

                # 4. GAMBAR HASIL (Di Frame Asli biar warnanya natural)
                frame_hasil = draw_boxes(frame, results, model.names)
                frame_rgb = cv2.cvtColor(frame_hasil, cv2.COLOR_BGR2RGB)

                with st.expander(f"📸 Hasil: {up_file.name}", expanded=False):
                    c1, c2 = st.columns(2)
                    c1.image(up_file, caption="Asli", use_container_width=True)
                    c2.image(
                        frame_rgb,
                        caption="Deteksi AI (TTA Active)",
                        use_container_width=True,
                    )

                os.remove(temp_path)

            prog_bar.empty()
            st.session_state["processed"] = True

            # Generate PDF
            st.session_state["pdf_bytes"] = create_pdf(
                st.session_state["stats"], len(uploaded_files)
            )
            st.success("✅ Selesai!")

    # TAMPILKAN HASIL
    if st.session_state["processed"]:
        st.divider()
        st.subheader("📊 Rangkuman Hasil")
        k1, k2, k3, k4 = st.columns(4)  # Cuma 4 Kolom skrg
        stats = st.session_state["stats"]

        k1.metric("Mentah", stats["Mentah"])
        k2.metric("Mengkal", stats["Mengkal"])
        k3.metric("Matang", stats["Matang"])
        k4.metric("Kematengan", stats["Kematengan"])

        st.divider()
        if st.session_state["pdf_bytes"]:
            st.download_button(
                label="📥 Download Laporan PDF",
                data=st.session_state["pdf_bytes"],
                file_name="Laporan_Sawit.pdf",
                mime="application/pdf",
            )

# =========================================
# MODE 2: CCTV
# =========================================
elif pilihan_mode == "📡 Mode IP Webcam / CCTV":
    st.title("📡 Monitoring CCTV Sawit")
    url = st.text_input("IP URL:", default_url)

    if st.button("▶️ Mulai Stream"):
        st_frame = st.empty()
        cap = cv2.VideoCapture(url)
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            frame = cv2.resize(frame, (1020, 600))

            # --- JURUS CLAHE (Biar Terang di Tumpukan) ---
            lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            cl = clahe.apply(l)
            limg = cv2.merge((cl, a, b))
            frame_enhanced = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)

            # Deteksi
            results = model(
                frame_enhanced, **detection_params_cctv, verbose=False
            )

            # Gambar Interface
            frame = draw_interface_and_count(
                frame, results, model.names, roi_config, bad_labels_config
            )
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            st_frame.image(frame_rgb, channels="RGB")
        cap.release()
        st.success("Stream berakhir.")
        