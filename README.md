# SPK Sarapan Sehat
### Sistem Pendukung Keputusan — Model Driven DSS
**Pipeline: KMKK (Bayes Classification) → AHP → SAW → Bayes Decision Evaluation**

---

## Deskripsi

Aplikasi SPK berbasis **Model Driven Decision Support System** yang merekomendasikan
kombinasi sarapan sehat secara personal berdasarkan profil kesehatan pengguna.

### Algoritma yang Digunakan

| Step | Metode | Fungsi |
|------|--------|--------|
| 1 | **KMKK – Bayes Classification** | Klasifikasi kebutuhan nutrisi user ke kelas: *Diet Sehat / Energi Tinggi / Seimbang* |
| 2 | **AHP – Analytical Hierarchy Process** | Menghasilkan bobot kriteria nutrisi (kalori, protein, lemak, karbohidrat, serat, vitamin) sesuai kelas KMKK |
| 3 | **SAW – Simple Additive Weighting** | Meranking kombinasi menu berdasarkan bobot AHP |
| 4 | **Bayes Decision Evaluation** | Evaluasi akhir: penalti/bonus otomatis per threshold kelas, risk level, skor final |

---

## Struktur Project

```
SPK_SARAPAN_SEHAT/
├── app.py              ← Entry point Flask
├── config.py           ← Konfigurasi DB & Flask
├── requirements.txt
├── README.md
├── .env
├── database/
│   └── database.sql    ← Schema + dummy data
├── datasets/
│   ├── nutrition.csv   ← Dataset nutrisi makanan
│   ├── nutrisi_tkpi.csv
│   └── indonesian_food_images/ ← Citra makanan
├── models/
│   ├── kmkk_bayes.py   ← STEP 1: Bayes Classification
│   ├── ahp_model.py    ← STEP 2: AHP
│   ├── saw_model.py    ← STEP 3: SAW
│   └── decision_bayes.py ← STEP 4: Bayes Evaluation
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   ├── form_user.html
│   ├── form_menu.html
│   └── hasil.html
└── static/
    ├── css/
    └── uploads/
```

---

## Cara Menjalankan

### 1. Prasyarat
- Python 3.10+
- MySQL Server (running)
- pip

### 2. Install dependensi
```bash
pip install -r requirements.txt
```

### 3. Buat database MySQL
```bash
mysql -u root -p < database/database.sql
```
Atau buka MySQL Workbench / phpMyAdmin, lalu import `database/database.sql`.

### 4. Konfigurasi koneksi DB
Edit `config.py` sesuai environment Anda:
```python
MYSQL_USER     = 'root'
MYSQL_PASSWORD = 'password_anda'
MYSQL_DB       = 'spk_sarapan_sehat'
```

### 5. Jalankan aplikasi
```bash
python app.py
```

### 6. Buka browser
```
http://localhost:5000
```

---

## Alur Penggunaan

1. **Dashboard** → klik "Mulai Rekomendasi"
2. **Form Profil** → isi data kesehatan (umur, aktivitas, target, dll.)
3. **Form Menu** → pilih kombinasi sarapan dari dropdown
4. **Hasil** → lihat:
   - Klasifikasi KMKK + grafik probabilitas Bayes
   - Bobot AHP + grafik pie
   - Ranking SAW (Top 10)
   - Top 5 Rekomendasi Final dengan Bayes Evaluation (risk level, skor final)

---

## Catatan Teknis

- **Bayes Classification** menggunakan log-sum-exp trick untuk stabilitas numerik
- **AHP** menghasilkan Consistency Ratio (CR); nilai < 0.10 dianggap konsisten
- **SAW** menggunakan normalisasi benefit/cost (lemak = cost)
- **Bayes Decision Evaluation** menerapkan threshold nutrisi per kelas KMKK

---

## Tech Stack
- Backend: **Flask 3.x** + Flask-SQLAlchemy
- Database: **MySQL**
- Frontend: **Bootstrap 5** + Bootstrap Icons
- Komputasi: **NumPy**
- Visualisasi: **Matplotlib** (inline base64 chart)
