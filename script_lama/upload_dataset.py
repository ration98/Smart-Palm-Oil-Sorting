import os
from roboflow import Roboflow

# --- 1. KONFIGURASI (GANTI KU NU AKANG) ---
API_KEY = "yWGKaLxEdWqdJHibcGE4"  # API Key Paraditt
WORKSPACE = "paraditt"
PROJECT_NAME = "oil-palm-fruit-ripeness-detectio-mxf6f-ucejm"  # Cek di URL Roboflow

# Lokasi folder 'train' di laptop Akang (Ganti nu leres!)
# Conto: "D:/Dataset/Sawit/train"
FOLDER_GAMBAR = r"D:\Work\Training AI\Proyek AI\Oil Palm FFB Ripeness.v1-oil-palm-fbb-ripeness-dataset-v1.yolov8\train\images"
FOLDER_LABEL = r"D:\Work\Training AI\Proyek AI\Oil Palm FFB Ripeness.v1-oil-palm-fbb-ripeness-dataset-v1.yolov8\train\labels"

# --- 2. KONEKSI KA ROBOFLOW ---
print("🔄 Nyambungkeun ka Roboflow...")
rf = Roboflow(api_key=API_KEY)
project = rf.workspace(WORKSPACE).project(PROJECT_NAME)

# --- 3. PROSES UPLOAD ---
images = os.listdir(FOLDER_GAMBAR)
print(f"🚀 Ngawitan upload {len(images)} gambar... (Ieu moal nge-lag siga di browser)")

sukses = 0
gagal = 0

for img_name in images:
    if img_name.endswith((".jpg", ".jpeg", ".png")):
        try:
            # Jalur lengkep gambar
            img_path = os.path.join(FOLDER_GAMBAR, img_name)

            # Jalur lengkep label (txt)
            # Ngaranna kedah sami. Misal: sawit1.jpg -> sawit1.txt
            label_name = os.path.splitext(img_name)[0] + ".txt"
            label_path = os.path.join(FOLDER_LABEL, label_name)

            # Cek mun labelna aya
            if os.path.exists(label_path):
                # Upload Gambar + Label sakaligus
                project.upload(
                    image_path=img_path,
                    annotation_path=label_path,
                    split="train",  # Langsung asupkeun ka Train
                    num_retry_uploads=3,
                )
                print(f"✅ Uploaded: {img_name}")
                sukses += 1
            else:
                # Mun eweuh label, upload gambarna hungkul
                project.upload(image_path=img_path, split="train")
                print(f"⚠️ Label eweuh, gambar wungkul: {img_name}")
                sukses += 1

        except Exception as e:
            print(f"❌ Gagal: {img_name} - {e}")
            gagal += 1

print("---")
print(f"🎉 RENGSE! Suksés: {sukses}, Gagal: {gagal}")
