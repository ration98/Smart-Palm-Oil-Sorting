import streamlit as st
import cv2
import tempfile
import os
import numpy as np
from PIL import Image
from streamlit_webrtc import webrtc_streamer, WebRtcMode

# --- IMPORT DARI FOLDER MODULES ---
from modules.detector import load_yolo_model, draw_boxes, draw_interface_and_count
from modules.reporter import create_pdf

# --- SETUP HALAMAN ---
st.set_page_config(page_title="Sawit AI Pro", page_icon="🌴", layout="wide")

# --- INISIALISASI STATE (BRANKAS PENYIMPANAN) ---
if "stats" not in st.session_state:
    st.session_state["stats"] = {
        "Mentah": 0,
        "Mengkal": 0,
        "Asak": 0,
        "Kematengan": 0,
        "Busuk": 0,
    }
if "pdf_bytes" not in st.session_state:
    st.session_state["pdf_bytes"] = None
if "processed" not in st.session_state:
    st.session_state["processed"] = False


# --- LOAD MODEL ---
@st.cache_resource
def get_model():
    return load_yolo_model("assets/best_sawit_ULTIMATE_STACK.pt")


try:
    model = get_model()
except Exception as e:
    st.error(f"⚠️ Model error: {e}. Cek folder assets!")
    st.stop()

# --- SIDEBAR & MENU ---
st.sidebar.title("🎛️ Menu Aplikasi")
pilihan_mode = st.sidebar.selectbox(
    "Pilih Mode:", ["📂 Mode Upload Poto", "📡 Mode IP Webcam / CCTV"]
)
st.sidebar.info("Sawit AI Modular v3.0 Final")

# =========================================
# MODE 1: UPLOAD POTO
# =========================================
if pilihan_mode == "📂 Mode Upload Poto":
    st.title("📂 Upload & Deteksi")

    uploaded_files = st.file_uploader(
        "Pilih Gambar", type=["jpg", "png", "jpeg", "webp"], accept_multiple_files=True
    )

    # Tombol Proses Manual biar user siap dulu
    if uploaded_files:
        if st.button("🚀 Mulai Proses Analisis"):
            # Reset Statistik dulu sebelum mulai
            st.session_state["stats"] = {
                "Mentah": 0,
                "Mengkal": 0,
                "Asak": 0,
                "Kematengan": 0,
                "Busuk": 0,
            }
            st.session_state["processed"] = False

            prog_bar = st.progress(0)

            # --- MULAI LOOPING ---
            for i, up_file in enumerate(uploaded_files):
                prog_bar.progress(
                    (i + 1) / len(uploaded_files), text=f"Memproses {up_file.name}..."
                )

                # 1. Simpan Temp
                with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as temp:
                    temp.write(up_file.read())
                    temp_path = temp.name

                # 2. Baca & Deteksi
                frame = cv2.imread(temp_path)
                results = model(frame, conf=0.25, verbose=False)

                # 3. UPDATE STATISTIK KE SESSION STATE (Bukan variabel biasa)
                for box in results[0].boxes:
                    cls_idx = int(box.cls[0])
                    label_inggris = model.names[cls_idx]

                    if label_inggris == "Immature":
                        st.session_state["stats"]["Mentah"] += 1
                    elif label_inggris == "PartiallyRipe":
                        st.session_state["stats"]["Mengkal"] += 1
                    elif label_inggris == "FullyRipe":
                        st.session_state["stats"]["Asak"] += 1
                    elif label_inggris == "OverRipe":
                        st.session_state["stats"]["Kematengan"] += 1
                    elif label_inggris == "Decayed":
                        st.session_state["stats"]["Busuk"] += 1

                # 4. Tampilkan Gambar (Langsung aja gak usah simpen di state biar enteng)
                frame_hasil = draw_boxes(frame, results, model.names)
                frame_rgb = cv2.cvtColor(frame_hasil, cv2.COLOR_BGR2RGB)

                with st.expander(f"📸 Hasil: {up_file.name}", expanded=False):
                    c1, c2 = st.columns(2)
                    c1.image(up_file, caption="Asli", use_container_width=True)
                    c2.image(frame_rgb, caption="Deteksi AI", use_container_width=True)

                os.remove(temp_path)

            prog_bar.empty()
            st.session_state["processed"] = True  # Tandai udah selesai

            # Generate PDF langsung dan simpen di memori
            st.session_state["pdf_bytes"] = create_pdf(
                st.session_state["stats"], len(uploaded_files)
            )
            st.success("✅ Selesai! Statistik tersimpan.")

    # --- TAMPILKAN HASIL (Di luar loop, baca dari SESSION STATE) ---
    if st.session_state["processed"]:
        st.divider()
        st.subheader("📊 Rangkuman Hasil")
        k1, k2, k3, k4, k5 = st.columns(5)
        # Ambil angka dari brankas (session_state)
        stats = st.session_state["stats"]

        k1.metric("Mentah", stats["Mentah"])
        k2.metric("Mengkal", stats["Mengkal"])
        k3.metric("Asak", stats["Asak"])
        k4.metric("Kematengan", stats["Kematengan"])
        k5.metric("Busuk", stats["Busuk"])

        st.divider()
        # Tombol Download Langsung Muncul (Gak perlu klik 'Buat PDF' lagi)
        if st.session_state["pdf_bytes"]:
            st.download_button(
                label="📥 Download Laporan PDF",
                data=st.session_state["pdf_bytes"],
                file_name="Laporan_Sawit.pdf",
                mime="application/pdf",
            )

# =========================================
# MODE 2: IP WEBCAM (Gak berubah, udah aman)
# =========================================
elif pilihan_mode == "📡 Mode IP Webcam / CCTV":
    st.title("📡 Monitoring CCTV Sawit")
    url = st.text_input("IP URL:", "http://192.168.1.XX:8080/video")

    if st.button("▶️ Mulai Stream"):
        st_frame = st.empty()
        cap = cv2.VideoCapture(url)
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                st.warning("Video putus / Menunggu koneksi...")
                break
            frame = cv2.resize(frame, (1020, 600))
            results = model(frame, conf=0.55, verbose=False)
            frame = draw_interface_and_count(frame, results, model.names)
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            st_frame.image(frame_rgb, channels="RGB")
        cap.release()
        st.success("Stream berakhir.")
