# 🌴 Sistem Deteksi Kematangan Kelapa Sawit (AI Powered)

Aplikasi cerdas berbasis **Computer Vision** untuk mendeteksi tingkat kematangan buah kelapa sawit secara otomatis. Aplikasi ini menggunakan model Deep Learning **YOLOv8** yang diintegrasikan dengan antarmuka web interaktif **Streamlit**.

![Python](https://img.shields.io/badge/Python-3.9%2B-blue)
![YOLOv8](https://img.shields.io/badge/AI-YOLOv8-green)
![Streamlit](https://img.shields.io/badge/Framework-Streamlit-red)

## ✨ Fitur Unggulan
Aplikasi ini memiliki dua mode utama:

### 1. 📂 Mode Upload (Batch Processing)
- **Multi-Upload:** Mampu memproses puluhan gambar sekaligus.
- **5 Kategori Deteksi:**
  - ❌ **Mentah** (Immature)
  - ⏳ **Mengkal** (Partially Ripe)
  - ✅ **Asak** (Fully Ripe)
  - ⚠️ **Kematengan** (Over Ripe)
  - ☠️ **Busuk** (Decayed)
- **PDF Reporting:** Otomatis membuat laporan rekapitulasi panen (Siap cetak untuk mandor/petani).

### 2. 🎥 Mode Live Camera (Real-Time)
- Deteksi langsung menggunakan Webcam Laptop/PC.
- **Visualisasi Custom:** Kotak deteksi berwarna-warni sesuai status kematangan 
    - Mentah = kotak merah
    - Matang = kotak hijau
    - Mengkal = kotak orange
    - Kematengan = kotak cokelat/oranye poek
    - Busuk = kotak abu
- Menampilkan persentase akurasi (Confidence Score) secara real-time.

## 🛠️ Instalasi

Pastikan Python sudah terinstall di komputer Anda.

1. **Clone/Download** repository ini.
2. **Buat Virtual Environment** (Disarankan):
   # bash
   python -m venv venv_sawit
   # Windows:
   venv_sawit\Scripts\activate
   # Mac/Linux:
   source venv_sawit/bin/activate
3. **Install Library** yang dibutuhkan:
   pip install -r requirements.txt

**▶️ Cara Menjalankan**
streamlit run app.py

**📂 Struktur File**
📦 Proyek_Sawit
 ┣ 📜 app.py             # Source code utama aplikasi
 ┣ 🧠 best_sawit.pt      # Model AI YOLOv8 (Otak Deteksi)
 ┣ 📄 requirements.txt   # Daftar library (dependencies)
 ┗ 📝 README.md          # Dokumentasi proyek

 🧠 Tentang Model AI
Model dilatih menggunakan dataset Palm Oil Ripeness dengan arsitektur YOLOv8 Small.
   1. Dataset: 4,700+ Gambar
   2. Akurasi (mAP): ~97%
   3. Classes: Immature, PartiallyRipe, FullyRipe, OverRipe, Decayed.

**Developed with ❤️ by Yefta Kurnia P**