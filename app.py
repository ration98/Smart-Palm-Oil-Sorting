import streamlit as st
from ultralytics import YOLO
from PIL import Image
import tempfile
import os
from fpdf import FPDF
from datetime import datetime
import cv2
import av  # Library audio-video
from streamlit_webrtc import webrtc_streamer, WebRtcMode  # Library WebRTC

# --- SETUP HALAMAN ---
st.set_page_config(page_title="Sawit AI Pro (WebRTC)", page_icon="🌴", layout="wide")


# --- LOAD MODEL ---
# Urang cache modelna supados teu beurat dimuat terus-terusan
@st.cache_resource
def load_model():
    # Pastikeun nami file ieu leres! (97 atanapi 95, nu aya di folder)
    return YOLO("best_sawit_ultimate_95.pt")


try:
    model = load_model()
except Exception as e:
    st.error(f"⚠️ File model teu kapendak! Pastikeun namina leres.")
    st.stop()


# --- FUNGSI PDF (Sami sareng sateuacanna) ---
def create_pdf(stats, total_images):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, txt="LAPORAN HASIL DETEKSI SAWIT", ln=True, align="C")
    pdf.set_font("Arial", "I", 10)
    pdf.cell(
        0,
        10,
        txt=f"Tanggal Cetak: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        ln=True,
        align="C",
    )
    pdf.line(10, 30, 200, 30)
    pdf.ln(15)

    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 10, txt="A. RINGKASAN EKSEKUTIF", ln=True)
    pdf.set_font("Arial", size=12)
    pdf.cell(0, 10, txt=f"Jumlah Sampel: {total_images} Poto", ln=True)
    pdf.ln(5)

    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 10, txt="B. RINCIAN KEMATANGAN", ln=True)
    pdf.set_font("Arial", size=12)

    kategori = ["Mentah", "Mengkal", "Asak", "Kematengan", "Busuk"]
    for k in kategori:
        pdf.cell(100, 10, txt=f"- {k}", border=1)
        pdf.cell(50, 10, txt=f"{stats[k]} Tandan", border=1, ln=True)

    pdf.ln(10)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 10, txt="C. REKOMENDASI", ln=True)
    pdf.set_font("Arial", size=12)

    if stats["Asak"] > 0:
        pdf.cell(0, 10, txt="- SEGERA PANEN: Ditemukan buah matang.", ln=True)
    if stats["Kematengan"] > 0:
        pdf.cell(0, 10, txt="- PRIORITAS: Angkut buah Kematengan.", ln=True)
    if stats["Busuk"] > 0:
        pdf.cell(0, 10, txt="- SORTIR: Buang buah busuk.", ln=True)
    if stats["Asak"] == 0 and stats["Kematengan"] == 0:
        pdf.cell(0, 10, txt="- TUNDA: Belum ada yang siap panen.", ln=True)

    return pdf.output(dest="S").encode("latin-1")


# --- FUNGSI CALLBACK WebRTC (Logika Deteksi per Frame) ---
def video_frame_callback(frame):
    # 1. Konversi Frame WebRTC ka format Gambar (NumPy)
    img = frame.to_ndarray(format="bgr24")

    # 2. Deteksi YOLO (Conf 0.25 keur video mah cekap)
    results = model(img, conf=0.25)

    # 3. Gambar Kotak (Custom Warna 5 Kategori)
    for box in results[0].boxes:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        cls_idx = int(box.cls[0])
        conf = float(box.conf[0])
        label_inggris = model.names[cls_idx]

        label_tampil = label_inggris
        color = (255, 255, 255)

        if label_inggris == "Immature":
            label_tampil = f"MENTAH ({conf*100:.0f}%)"
            color = (0, 0, 255)  # Beureum
        elif label_inggris == "PartiallyRipe":
            label_tampil = f"MENGKAL ({conf*100:.0f}%)"
            color = (0, 165, 255)  # Oranye
        elif label_inggris == "FullyRipe":
            label_tampil = f"ASAK ({conf*100:.0f}%)"
            color = (0, 255, 0)  # Hejo
        elif label_inggris == "OverRipe":
            label_tampil = f"KEMATENGAN ({conf*100:.0f}%)"
            color = (0, 69, 255)  # Oranye Poek
        elif label_inggris == "Decayed":
            label_tampil = f"BUSUK ({conf*100:.0f}%)"
            color = (128, 128, 128)  # Abu

        # Gambar Kotak & Label
        cv2.rectangle(img, (x1, y1), (x2, y2), color, 3)
        (w, h), _ = cv2.getTextSize(label_tampil, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
        cv2.rectangle(img, (x1, y1 - 25), (x1 + w, y1), color, -1)
        cv2.putText(
            img,
            label_tampil,
            (x1, y1 - 5),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2,
        )

    # 4. Kembalikeun gambar nu tos dicoretan ka WebRTC
    return av.VideoFrame.from_ndarray(img, format="bgr24")


# --- SIDEBAR MENU ---
st.sidebar.title("🎛️ Menu Aplikasi")
pilihan_mode = st.sidebar.selectbox(
    "Pilih Mode:", ["📂 Mode Upload Poto", "🎥 Mode Live Kamera (HP/Laptop)"]
)

st.sidebar.markdown("---")
st.sidebar.info("Aplikasi Deteksi Sawit v3.0 (WebRTC Support)")

# =========================================
# MODE 1: UPLOAD POTO (PERBAIKAN WARNA & DETEKSI)
# =========================================
if pilihan_mode == "📂 Mode Upload Poto":
    st.title("📂 Deteksi Sawit (Upload)")
    st.write("Mode ieu kanggo nganalisis poto tina galeri.")

    uploaded_files = st.file_uploader(
        "Pilih Gambar", type=["jpg", "png", "jpeg"], accept_multiple_files=True
    )

    if uploaded_files:
        st.success(f"✅ {len(uploaded_files)} gambar dipilih.")
        global_stats = {
            "Mentah": 0,
            "Mengkal": 0,
            "Asak": 0,
            "Kematengan": 0,
            "Busuk": 0,
        }

        my_bar = st.progress(0)

        for i, uploaded_file in enumerate(uploaded_files):
            persen = int(((i + 1) / len(uploaded_files)) * 100)
            my_bar.progress(persen, text=f"Proses gambar {i+1}...")

            image = Image.open(uploaded_file).convert("RGB")
            with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as temp_file:
                image.save(temp_file.name)
                temp_path = temp_file.name

            # --- PERBAIKAN: CONFIDENCE JADI 0.15 ---
            results = model.predict(source=temp_path, conf=0.15, imgsz=640)
            result = results[0]

            for box in result.boxes:
                cls_idx = int(box.cls.cpu().numpy())
                lbl = model.names[cls_idx]
                if lbl == "Immature":
                    global_stats["Mentah"] += 1
                elif lbl == "PartiallyRipe":
                    global_stats["Mengkal"] += 1
                elif lbl == "FullyRipe":
                    global_stats["Asak"] += 1
                elif lbl == "OverRipe":
                    global_stats["Kematengan"] += 1
                elif lbl == "Decayed":
                    global_stats["Busuk"] += 1

            with st.expander(f"Hasil Gambar {i+1}"):
                c1, c2 = st.columns(2)
                c1.image(image, caption="Asli", use_container_width=True)

                # --- PERBAIKAN: WARNA BGR -> RGB ---
                res_plotted = result.plot()[:, :, ::-1]
                c2.image(res_plotted, caption="Deteksi", use_container_width=True)

            os.remove(temp_path)

        st.divider()
        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("Mentah", global_stats["Mentah"])
        k2.metric("Mengkal", global_stats["Mengkal"])
        k3.metric("Asak", global_stats["Asak"])
        k4.metric("Kematengan", global_stats["Kematengan"])
        k5.metric("Busuk", global_stats["Busuk"])

        pdf_data = create_pdf(global_stats, len(uploaded_files))
        st.download_button(
            "📥 Download Laporan PDF",
            data=pdf_data,
            file_name="Laporan_Sawit.pdf",
            mime="application/pdf",
        )

# =========================================
# MODE 2: LIVE KAMERA (WebRTC)
# =========================================
elif pilihan_mode == "🎥 Mode Live Kamera (HP/Laptop)":
    st.title("🎥 Live Camera (WebRTC)")
    st.write(
        """
    Fitur ieu ngagunakeun téknologi WebRTC. 
    - Upami di Laptop: Webcam Laptop hurung.
    - Upami di HP: Kamera HP hurung (Kedah HTTPS).
    """
    )

    # --- TRIK SUPADOS VIDEONA ALIT & DI TENGAH ---
    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        webrtc_streamer(
            key="sawit-detector",
            mode=WebRtcMode.SENDRECV,
            video_frame_callback=video_frame_callback,
            media_stream_constraints={"video": True, "audio": False},
            async_processing=True,
        )
