-- ============================================================
-- DATABASE: spk_sarapan_sehat  (v3 — full fix)
-- SPK Sarapan Sehat - Model Driven DSS
-- KMKK (Yager 1993) + AHP + SAW + Bayes Decision Evaluation
-- ============================================================

CREATE DATABASE IF NOT EXISTS spk_sarapan_sehat CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE spk_sarapan_sehat;

-- ============================================================
-- TABLE: users  (+ kondisi_penyakit — fix kekurangan #1)
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    nama                VARCHAR(100) NOT NULL,
    umur                INT NOT NULL,
    aktivitas_harian    ENUM('ringan','sedang','berat') NOT NULL,
    target_kesehatan    ENUM('diet','energi','seimbang') NOT NULL,
    kondisi_tubuh       ENUM('normal','kurus','gemuk','atletis') NOT NULL,
    kondisi_penyakit    ENUM('tidak_ada','diabetes','hipertensi','kolesterol','asam_urat','maag','anemia') NOT NULL DEFAULT 'tidak_ada',
    waktu_aktivitas     ENUM('pagi','siang','malam') NOT NULL,
    preferensi_makanan  ENUM('semua','vegetarian','non_vegetarian') NOT NULL,
    created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- TABLE: menu_nasi
-- ============================================================
CREATE TABLE IF NOT EXISTS menu_nasi (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    nama         VARCHAR(100) NOT NULL,
    kalori       FLOAT NOT NULL,
    protein      FLOAT NOT NULL,
    lemak        FLOAT NOT NULL,
    karbohidrat  FLOAT NOT NULL,
    serat        FLOAT NOT NULL,
    vitamin      FLOAT NOT NULL,
    vegetarian   TINYINT(1) DEFAULT 1,
    tag_penyakit VARCHAR(255) DEFAULT '' COMMENT 'penyakit yang sebaiknya HINDARI menu ini, pisah koma'
);

-- ============================================================
-- TABLE: menu_lauk
-- ============================================================
CREATE TABLE IF NOT EXISTS menu_lauk (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    nama         VARCHAR(100) NOT NULL,
    kalori       FLOAT NOT NULL,
    protein      FLOAT NOT NULL,
    lemak        FLOAT NOT NULL,
    karbohidrat  FLOAT NOT NULL,
    serat        FLOAT NOT NULL,
    vitamin      FLOAT NOT NULL,
    vegetarian   TINYINT(1) DEFAULT 0,
    tag_penyakit VARCHAR(255) DEFAULT '' COMMENT 'penyakit yang sebaiknya HINDARI menu ini'
);

-- ============================================================
-- TABLE: menu_sayur
-- ============================================================
CREATE TABLE IF NOT EXISTS menu_sayur (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    nama         VARCHAR(100) NOT NULL,
    kalori       FLOAT NOT NULL,
    protein      FLOAT NOT NULL,
    lemak        FLOAT NOT NULL,
    karbohidrat  FLOAT NOT NULL,
    serat        FLOAT NOT NULL,
    vitamin      FLOAT NOT NULL,
    vegetarian   TINYINT(1) DEFAULT 1,
    tag_penyakit VARCHAR(255) DEFAULT ''
);

-- ============================================================
-- TABLE: menu_buah
-- ============================================================
CREATE TABLE IF NOT EXISTS menu_buah (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    nama         VARCHAR(100) NOT NULL,
    kalori       FLOAT NOT NULL,
    protein      FLOAT NOT NULL,
    lemak        FLOAT NOT NULL,
    karbohidrat  FLOAT NOT NULL,
    serat        FLOAT NOT NULL,
    vitamin      FLOAT NOT NULL,
    vegetarian   TINYINT(1) DEFAULT 1,
    tag_penyakit VARCHAR(255) DEFAULT ''
);

-- ============================================================
-- TABLE: menu_minuman
-- ============================================================
CREATE TABLE IF NOT EXISTS menu_minuman (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    nama         VARCHAR(100) NOT NULL,
    kalori       FLOAT NOT NULL,
    protein      FLOAT NOT NULL,
    lemak        FLOAT NOT NULL,
    karbohidrat  FLOAT NOT NULL,
    serat        FLOAT NOT NULL,
    vitamin      FLOAT NOT NULL,
    vegetarian   TINYINT(1) DEFAULT 1,
    tag_penyakit VARCHAR(255) DEFAULT ''
);

-- ============================================================
-- TABLE: histori_keputusan  (fix kekurangan #4 — simpan ke DB)
-- Menyimpan seluruh hasil proses SPK per sesi user
-- ============================================================
CREATE TABLE IF NOT EXISTS histori_keputusan (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    user_id             INT NOT NULL,
    -- Profil user snapshot
    nama_user           VARCHAR(100),
    umur                INT,
    aktivitas           VARCHAR(50),
    target              VARCHAR(50),
    kondisi_tubuh       VARCHAR(50),
    kondisi_penyakit    VARCHAR(50),
    waktu               VARCHAR(50),
    preferensi          VARCHAR(50),
    -- Hasil KMKK
    kelas_kmkk          VARCHAR(50),
    skor_owa_diet       VARCHAR(10),
    skor_owa_energi     VARCHAR(10),
    skor_owa_seimbang   VARCHAR(10),
    -- Menu pilihan user
    nasi_pilihan        VARCHAR(100),
    lauk_pilihan        VARCHAR(100),
    sayur_pilihan       VARCHAR(100),
    buah_pilihan        VARCHAR(100),
    minuman_pilihan     VARCHAR(100),
    -- Ranking hasil user
    ranking_saw         INT,
    skor_saw            FLOAT,
    skor_final          FLOAT,
    risk_level          ENUM('Rendah','Sedang','Tinggi'),
    -- Rekomendasi #1 terbaik
    rekomendasi_terbaik VARCHAR(255),
    skor_rekomendasi    FLOAT,
    -- Timestamp
    created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ============================================================
-- TABLE: nutrisi_menu
-- ============================================================
CREATE TABLE IF NOT EXISTS nutrisi_menu (
    id                INT AUTO_INCREMENT PRIMARY KEY,
    user_id           INT,
    nasi_id           INT,
    lauk_id           INT,
    sayur_id          INT,
    buah_id           INT,
    minuman_id        INT,
    total_kalori      FLOAT,
    total_protein     FLOAT,
    total_lemak       FLOAT,
    total_karbohidrat FLOAT,
    total_serat       FLOAT,
    total_vitamin     FLOAT,
    created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ============================================================
-- TABLE: hasil_kmkk
-- ============================================================
CREATE TABLE IF NOT EXISTS hasil_kmkk (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT,
    kelas_kmkk      ENUM('Diet Sehat','Energi Tinggi','Seimbang') NOT NULL,
    skor_diet       VARCHAR(10),
    skor_energi     VARCHAR(10),
    skor_seimbang   VARCHAR(10),
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ============================================================
-- TABLE: bobot_ahp
-- ============================================================
CREATE TABLE IF NOT EXISTS bobot_ahp (
    id                INT AUTO_INCREMENT PRIMARY KEY,
    user_id           INT,
    kelas_kmkk        VARCHAR(50),
    w_kalori          FLOAT,
    w_protein         FLOAT,
    w_lemak           FLOAT,
    w_karbohidrat     FLOAT,
    w_serat           FLOAT,
    w_vitamin         FLOAT,
    consistency_ratio FLOAT,
    created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ============================================================
-- TABLE: hasil_saw
-- ============================================================
CREATE TABLE IF NOT EXISTS hasil_saw (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT,
    menu_kombinasi  VARCHAR(255),
    skor_saw        FLOAT,
    ranking         INT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ============================================================
-- TABLE: rekomendasi_final
-- ============================================================
CREATE TABLE IF NOT EXISTS rekomendasi_final (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT,
    nasi            VARCHAR(100),
    lauk            VARCHAR(100),
    sayur           VARCHAR(100),
    buah            VARCHAR(100),
    minuman         VARCHAR(100),
    skor_final      FLOAT,
    risk_level      ENUM('Rendah','Sedang','Tinggi'),
    ranking         INT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ============================================================
-- DUMMY DATA: menu_nasi
-- vegetarian=1 artinya cocok untuk vegetarian
-- tag_penyakit = penyakit yang HARUS HINDARI menu ini
-- ============================================================
INSERT INTO menu_nasi (nama, kalori, protein, lemak, karbohidrat, serat, vitamin, vegetarian, tag_penyakit) VALUES
('Nasi Putih',     130, 2.7, 0.3, 28.2, 0.4, 1.0, 1, 'diabetes'),
('Nasi Merah',     111, 2.6, 0.9, 23.5, 1.8, 2.5, 1, ''),
('Nasi Jagung',    96,  3.4, 1.2, 21.0, 2.4, 3.0, 1, ''),
('Nasi Shirataki', 9,   0.2, 0.1, 2.0,  1.5, 0.5, 1, ''),
('Oatmeal',        68,  2.4, 1.4, 12.0, 1.7, 2.0, 1, '');

-- ============================================================
-- DUMMY DATA: menu_lauk
-- ============================================================
INSERT INTO menu_lauk (nama, kalori, protein, lemak, karbohidrat, serat, vitamin, vegetarian, tag_penyakit) VALUES
('Telur Rebus',    78,  6.3, 5.3,  0.6, 0.0, 1.5, 0, 'kolesterol'),
('Ayam Panggang',  165, 31.0, 3.6, 0.0, 0.0, 2.0, 0, 'asam_urat'),
('Ikan Tuna',      132, 28.0, 1.0, 0.0, 0.0, 3.5, 0, 'asam_urat'),
('Tempe',          193, 18.5, 10.8, 9.4, 1.4, 2.5, 1, ''),
('Tahu',           76,  8.1, 4.2,  2.0, 0.3, 1.0, 1, ''),
('Dada Ayam',      120, 26.0, 1.4, 0.0, 0.0, 2.2, 0, 'asam_urat,kolesterol'),
('Daging Sapi',    250, 26.1, 15.0, 0.0, 0.0, 2.0, 0, 'kolesterol,asam_urat,hipertensi'),
('Omelette Sayur', 154, 10.5, 11.0, 3.5, 1.0, 3.0, 0, 'kolesterol,hipertensi');

-- ============================================================
-- DUMMY DATA: menu_sayur
-- ============================================================
INSERT INTO menu_sayur (nama, kalori, protein, lemak, karbohidrat, serat, vitamin, vegetarian, tag_penyakit) VALUES
('Brokoli',        34,  2.8, 0.4, 6.6,  2.6, 8.9, 1, ''),
('Bayam',          23,  2.9, 0.4, 3.6,  2.2, 9.4, 1, ''),
('Wortel',         41,  0.9, 0.2, 9.6,  2.8, 7.5, 1, ''),
('Selada',         15,  1.4, 0.2, 2.9,  1.3, 5.5, 1, ''),
('Tumis Kangkung', 30,  3.2, 0.5, 5.4,  2.5, 7.0, 1, '');

-- ============================================================
-- DUMMY DATA: menu_buah
-- ============================================================
INSERT INTO menu_buah (nama, kalori, protein, lemak, karbohidrat, serat, vitamin, vegetarian, tag_penyakit) VALUES
('Pisang',         89,  1.1, 0.3, 23.0, 2.6, 5.0, 1, 'diabetes'),
('Apel',           52,  0.3, 0.2, 14.0, 2.4, 4.6, 1, ''),
('Pepaya',         43,  0.5, 0.3, 11.0, 1.7, 6.2, 1, ''),
('Jeruk',          47,  0.9, 0.1, 12.0, 2.4, 7.0, 1, 'maag'),
('Alpukat',        160, 2.0, 15.0, 9.0, 6.7, 3.5, 1, '');

-- ============================================================
-- DUMMY DATA: menu_minuman
-- ============================================================
INSERT INTO menu_minuman (nama, kalori, protein, lemak, karbohidrat, serat, vitamin, vegetarian, tag_penyakit) VALUES
('Air Putih',          0,   0.0, 0.0, 0.0,  0.0, 0.0, 1, ''),
('Susu Rendah Lemak',  42,  3.4, 1.0, 5.0,  0.0, 2.5, 1, ''),
('Susu Protein',       120, 20.0, 1.5, 5.0, 0.0, 3.0, 1, ''),
('Jus Buah',           45,  0.5, 0.2, 11.0, 0.5, 4.5, 1, 'diabetes'),
('Smoothie',           85,  2.0, 1.5, 17.0, 2.0, 5.0, 1, 'diabetes'),
('Teh Hijau',          2,   0.2, 0.0, 0.5,  0.0, 1.5, 1, 'maag,anemia'),
('Kopi Hitam',         5,   0.3, 0.0, 1.0,  0.0, 0.5, 1, 'maag,anemia,hipertensi');