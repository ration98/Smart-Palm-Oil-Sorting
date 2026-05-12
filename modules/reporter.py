from fpdf import FPDF
from datetime import datetime


def create_pdf(stats, total_images):
    pdf = FPDF()
    pdf.add_page()

    # 1. JUDUL & HEADER
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, txt="LAPORAN HASIL DETEKSI SAWIT", ln=True, align="C")

    # Tanggal (Format Rapi: Tahun-Bulan-Hari Jam:Menit:Detik)
    pdf.set_font("Arial", "I", 10)
    tanggal_skrg = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    pdf.cell(0, 10, txt=f"Tanggal Cetak: {tanggal_skrg}", ln=True, align="C")

    # Garis Pembatas
    pdf.line(10, 30, 200, 30)
    pdf.ln(15)

    # 2. RINGKASAN
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 10, txt="A. RINGKASAN EKSEKUTIF", ln=True)
    pdf.set_font("Arial", size=12)
    pdf.cell(0, 10, txt=f"Jumlah Sampel: {total_images} Foto", ln=True)
    pdf.ln(5)

    # 3. RINCIAN DATA (INI YANG KEMAREN ILANG DI KODE LU)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 10, txt="B. RINCIAN KEMATANGAN", ln=True)
    pdf.set_font("Arial", size=12)

    kategori = ["Mentah", "Mengkal", "Matang", "Kematengan"]
    for k in kategori:
        # Ambil data dari stats, kalau gak ada anggap 0
        jumlah = stats.get(k, 0)
        # Tulis ke tabel PDF
        pdf.cell(100, 10, txt=f"- {k}", border=1)
        pdf.cell(50, 10, txt=f"{jumlah} Tandan", border=1, ln=True)

    pdf.ln(10)

    # 4. REKOMENDASI OTOMATIS
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 10, txt="C. REKOMENDASI SISTEM", ln=True)
    pdf.set_font("Arial", size=12)

    ada_masalah = False

    if stats.get("Matang", 0) > 0:
        pdf.cell(0, 10, txt="- PANEN: Ditemukan buah matang (Matang).", ln=True)

    if stats.get("Kematengan", 0) > 0:
        pdf.cell(
            0,
            10,
            txt="- PRIORITAS: Segera angkut yang Kematengan (Asam Tinggi).",
            ln=True,
        )
        ada_masalah = True



    if stats.get("Mentah", 0) > 0 or stats.get("Mengkal", 0) > 0:
        pdf.cell(
            0,
            10,
            txt="- TUNDA: Mentah/Mengkal jangan dipanen (Rendemen Rendah).",
            ln=True,
        )
        ada_masalah = True

    if not ada_masalah and stats.get("Matang", 0) == 0:
        pdf.cell(0, 10, txt="- INFO: Belum ada deteksi signifikan.", ln=True)

    # Kembalikan data PDF
    return pdf.output(dest="S").encode("latin-1")
