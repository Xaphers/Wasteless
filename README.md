# WasteLess v2 — Asisten Prediksi Food Waste & Optimasi Dapur Berbasis AI

Prototype full-stack untuk tugas mata pelajaran **Artificial Intelligence**, berfokus pada pengurangan *food waste* di restoran (**SDG #12 — Responsible Consumption and Production** dan **SDG #13 — Climate Action**).

> **Catatan Transparansi Data:** Seluruh data historis awal (`180 hari`, `1.800 baris penjualan`) pada prototype ini merupakan **data simulasi berlabel** (`is_simulated = 1`) yang tersimpan di SQLite (`data/wasteless.db`) dan diekspor ke CSV (`data/simulated_restaurant_data.csv`).

---

## Fitur Utama Versi v2 (User-Friendly + AI Model Studio)

1. **Peluncuran 1-Klik Tanpa Ribet (`start-wasteless.bat` / `start-wasteless.sh`)**:
   - Backend FastAPI otomatis menyajikan Web UI siap pakai langsung di `http://127.0.0.1:8000/` (tidak wajib menjalankan 2 terminal jika ingin langsung demo).
   - Source code React + Vite + Tailwind + Recharts lengkap tetap tersedia di `frontend/src/` jika ingin menjalankan mode Vite dev (`http://localhost:5173`).
2. **Lebih User-Friendly untuk Staf & Manajer Restoran**:
   - **Alur Kerja Harian 4 Langkah** yang bisa diklik langsung dari halaman Ringkasan.
   - **Quick-Switch Kebijakan Safety Stock**: Hemat Limbah (`6%`), Seimbang (`10%`), atau Anti Habis (`15%`).
   - **Simulator Skenario 1-Klik**: Hari Kerja Normal, Hari Hujan Deras, Diskon/Promo Aktif, Libur & Acara Lokal + **Proyeksi 7 Hari ke Depan**.
   - **Rencana Masak Interaktif**: Tombol stepper `− / +`, tombol **"Setujui Semua Saran AI"**, salin checklist dapur siap kirim ke WhatsApp, dan **Kebutuhan Bahan Baku Total (FEFO)** untuk memprioritaskan bahan yang hampir kadaluwarsa.
   - **Pencatatan Limbah Quick-Tap**: Pilih cepat porsi/kg dengan preview langsung estimasi biaya Rp dan CO₂e sebelum menyimpan, plus unduh CSV.
3. **Studio Model AI (`POST /api/models/tune` & `POST /api/models/train`)**:
   - **Auto-Tune Hyperparameter Bebas Data Leakage**: Validasi kronologis bertingkat (*inner validation* sebelum *holdout test* 28 hari) untuk memilih kombinasi parameter terbaik otomatis.
   - **Pelatihan Kustom & Evaluasi Backtest 28 Hari**: Atur jumlah pohon Random Forest, kedalaman pohon, dan Gradient Boosting langsung dari UI atau REST API, lengkap dengan perbandingan MAE, RMSE, WAPE, *Feature Importance*, dan riwayat pelatihan (`training_runs`).
4. **Dual-Backend ML Engine (`backend/app/ml_engine.py`)**:
   - Otomatis menggunakan `scikit-learn` bila terpasang, atau berjalan mulus menggunakan mesin ML **Pure-Python CART Random Forest + Gradient Boosting + Hybrid Ensemble** tanpa ketergantungan paket eksternal berat.

---

## Cara Menjalankan via Terminal

### 1. Backend + Web Dashboard (1 Terminal, Sudah Termasuk UI)

**Windows (CMD / PowerShell):**
```bat
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**Mac / Linux:**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
*(Opsional)* Pasang `pip install pandas numpy scikit-learn` untuk mengaktifkan engine `scikit-learn`.

Setelah berjalan, buka `http://127.0.0.1:8000` di browser (dokumentasi Swagger API tersedia di `http://127.0.0.1:8000/docs`).

### 2. Opsi 1-Klik
- **Windows:** Klik dua kali `start-wasteless.bat`.
- **Mac / Linux:** Jalankan `chmod +x start-wasteless.sh && ./start-wasteless.sh`.

### 3. Opsional — Mode Dev React + Vite (Terminal ke-2, Backend Tetap Jalan)
```bash
cd frontend
npm install
npm run dev
```
Lalu buka `http://localhost:5173`.

### 4. Reset Data Simulasi (Jika Diperlukan)
```bash
cd backend
python -m app.seed_data
```
