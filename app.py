"""
app.py - SPK Sarapan Sehat  (v3 — full fix)
Framework: Flask + SQLAlchemy + Bootstrap 5
Pipeline: KMKK (Yager 1993) → AHP → SAW → Bayes Decision Evaluation

Perbaikan v3:
  [Fix] Operator ⊕ KMKK sesuai PDF: Max (bukan ambigu)
  [Fix #1] Input kondisi penyakit (diabetes, hipertensi, dll.)
  [Fix #2] Makna tidak sehat + pantangan per penyakit
  [Fix #3] Histori keputusan tersimpan ke DB
  [Fix #4] Admin panel CRUD menu
  [Fix #5] Filter menu berdasarkan preferensi & penyakit
  [Fix #6] Explainability — penjelasan mengapa menu direkomendasikan
  [Fix #7] Daftar makanan tidak sehat per profil user
  [Fix #8] Penyimpanan histori ke tabel histori_keputusan
"""

import json
import base64
import io
import os
import sys

from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from flask_sqlalchemy import SQLAlchemy
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))

from models.kmkk_model   import classify as kmkk_classify, get_makna_tidak_sehat, get_pantangan_penyakit, PANTANGAN_PENYAKIT
from models.ahp_model    import compute_ahp
from models.saw_model    import rank_menus, build_combinations, single_combination, log_pipeline, get_pipeline_summary
from models.decision_bayes import evaluate as bayes_evaluate

# Import Vision & Chatbot AI
from models.vision_service import deteksi_makanan
from models.chatbot_service import tanya_chatbot
import pandas as pd

from config import Config

app = Flask(__name__)
app.config.from_object(Config)
db = SQLAlchemy(app)

app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'uploads')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            flash('Silakan login sebagai admin terlebih dahulu.', 'warning')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function


# ============================================================
# ORM Models
# ============================================================
class User(db.Model):
    __tablename__ = 'users'
    id                  = db.Column(db.Integer, primary_key=True)
    nama                = db.Column(db.String(100))
    umur                = db.Column(db.Integer)
    aktivitas_harian    = db.Column(db.String(20))
    target_kesehatan    = db.Column(db.String(20))
    kondisi_tubuh       = db.Column(db.String(20))
    kondisi_penyakit    = db.Column(db.String(30), default='tidak_ada')
    waktu_aktivitas     = db.Column(db.String(20))
    preferensi_makanan  = db.Column(db.String(30))
    berat_badan         = db.Column(db.Float, nullable=True)
    tinggi_badan        = db.Column(db.Float, nullable=True)
    jenis_kelamin       = db.Column(db.String(10), nullable=True)
    foto_makanan        = db.Column(db.String(255), nullable=True)
    hasil_deteksi_makanan = db.Column(db.String(100), nullable=True)

class HistoriKeputusan(db.Model):
    __tablename__ = 'histori_keputusan'
    id                  = db.Column(db.Integer, primary_key=True)
    user_id             = db.Column(db.Integer, db.ForeignKey('users.id'))
    nama_user           = db.Column(db.String(100))
    umur                = db.Column(db.Integer)
    aktivitas           = db.Column(db.String(50))
    target              = db.Column(db.String(50))
    kondisi_tubuh       = db.Column(db.String(50))
    kondisi_penyakit    = db.Column(db.String(50))
    waktu               = db.Column(db.String(50))
    preferensi          = db.Column(db.String(50))
    kelas_kmkk          = db.Column(db.String(50))
    skor_owa_diet       = db.Column(db.String(10))
    skor_owa_energi     = db.Column(db.String(10))
    skor_owa_seimbang   = db.Column(db.String(10))
    nasi_pilihan        = db.Column(db.String(100))
    lauk_pilihan        = db.Column(db.String(100))
    sayur_pilihan       = db.Column(db.String(100))
    buah_pilihan        = db.Column(db.String(100))
    minuman_pilihan     = db.Column(db.String(100))
    ranking_saw         = db.Column(db.Integer)
    skor_saw            = db.Column(db.Float)
    skor_final          = db.Column(db.Float)
    risk_level          = db.Column(db.String(20))
    rekomendasi_terbaik = db.Column(db.String(255))
    skor_rekomendasi    = db.Column(db.Float)
    berat_badan         = db.Column(db.Float, nullable=True)
    tinggi_badan        = db.Column(db.Float, nullable=True)
    jenis_kelamin       = db.Column(db.String(10), nullable=True)
    foto_makanan        = db.Column(db.String(255), nullable=True)
    hasil_deteksi_makanan = db.Column(db.String(100), nullable=True)
    created_at          = db.Column(db.DateTime, server_default=db.func.now())

class MenuNasi(db.Model):
    __tablename__ = 'menu_nasi'
    id           = db.Column(db.Integer, primary_key=True)
    nama         = db.Column(db.String(100))
    kalori       = db.Column(db.Float)
    protein      = db.Column(db.Float)
    lemak        = db.Column(db.Float)
    karbohidrat  = db.Column(db.Float)
    serat        = db.Column(db.Float)
    vitamin      = db.Column(db.Float)
    vegetarian   = db.Column(db.Integer, default=1)
    tag_penyakit = db.Column(db.String(255), default='')

class MenuLauk(db.Model):
    __tablename__ = 'menu_lauk'
    id           = db.Column(db.Integer, primary_key=True)
    nama         = db.Column(db.String(100))
    kalori       = db.Column(db.Float)
    protein      = db.Column(db.Float)
    lemak        = db.Column(db.Float)
    karbohidrat  = db.Column(db.Float)
    serat        = db.Column(db.Float)
    vitamin      = db.Column(db.Float)
    vegetarian   = db.Column(db.Integer, default=0)
    tag_penyakit = db.Column(db.String(255), default='')

class MenuSayur(db.Model):
    __tablename__ = 'menu_sayur'
    id           = db.Column(db.Integer, primary_key=True)
    nama         = db.Column(db.String(100))
    kalori       = db.Column(db.Float)
    protein      = db.Column(db.Float)
    lemak        = db.Column(db.Float)
    karbohidrat  = db.Column(db.Float)
    serat        = db.Column(db.Float)
    vitamin      = db.Column(db.Float)
    vegetarian   = db.Column(db.Integer, default=1)
    tag_penyakit = db.Column(db.String(255), default='')

class MenuBuah(db.Model):
    __tablename__ = 'menu_buah'
    id           = db.Column(db.Integer, primary_key=True)
    nama         = db.Column(db.String(100))
    kalori       = db.Column(db.Float)
    protein      = db.Column(db.Float)
    lemak        = db.Column(db.Float)
    karbohidrat  = db.Column(db.Float)
    serat        = db.Column(db.Float)
    vitamin      = db.Column(db.Float)
    vegetarian   = db.Column(db.Integer, default=1)
    tag_penyakit = db.Column(db.String(255), default='')

class MenuMinuman(db.Model):
    __tablename__ = 'menu_minuman'
    id           = db.Column(db.Integer, primary_key=True)
    nama         = db.Column(db.String(100))
    kalori       = db.Column(db.Float)
    protein      = db.Column(db.Float)
    lemak        = db.Column(db.Float)
    karbohidrat  = db.Column(db.Float)
    serat        = db.Column(db.Float)
    vitamin      = db.Column(db.Float)
    vegetarian   = db.Column(db.Integer, default=1)
    tag_penyakit = db.Column(db.String(255), default='')

# ============================================================
# Helpers
# ============================================================
def row_to_dict(row):
    return {c.name: getattr(row, c.name) for c in row.__table__.columns}

def filter_menu_by_pref_penyakit(menu_list, preferensi, penyakit):
    """Fix #5 — Filter menu untuk form pilih menu (tampilan user)."""
    pantangan_nama = get_pantangan_penyakit(penyakit).get('pantangan_menu', [])
    hasil = []
    active_penyakit_list = [p.strip() for p in penyakit.split(',') if p.strip()]
    for item in menu_list:
        d = row_to_dict(item)
        if preferensi == 'vegetarian' and d.get('vegetarian', 1) == 0:
            continue
        tags = [t.strip() for t in d.get('tag_penyakit', '').split(',') if t.strip()]
        has_tag_match = any(p in tags for p in active_penyakit_list)
        if penyakit != 'tidak_ada' and has_tag_match:
            continue
        if d.get('nama') in pantangan_nama:
            continue
        hasil.append(d)
    return hasil

def get_top_individual_items(items, bobot, top_n=6):
    """
    Mengambil top_n item dari daftar menu berdasarkan utility score yang disesuaikan
    dengan bobot AHP dari kelas gizi user.
    """
    if not items:
        return []
    
    criteria = ['kalori', 'protein', 'lemak', 'karbohidrat', 'serat', 'vitamin']
    benefit = {
        'kalori':       True,
        'protein':      True,
        'lemak':        False,
        'karbohidrat':  True,
        'serat':        True,
        'vitamin':      True,
    }
    
    # Cari nilai maksimum untuk normalisasi
    max_vals = {}
    for crit in criteria:
        vals = [item.get(crit, 0.0) for item in items]
        max_vals[crit] = max(vals) if vals else 1.0
        if max_vals[crit] == 0:
            max_vals[crit] = 1.0

    scored = []
    for item in items:
        score = 0.0
        for crit in criteria:
            val = item.get(crit, 0.0)
            norm_val = val / max_vals[crit]
            w = bobot.get(crit, 1.0 / len(criteria))
            if benefit[crit]:
                score += norm_val * w
            else:
                score -= norm_val * w
        scored.append((score, item))
    
    # Urutkan berdasarkan score tertinggi
    scored.sort(key=lambda x: x[0], reverse=True)
    return [x[1] for x in scored[:top_n]]

def draw_bounding_boxes(image_path, components):
    """
    Menggambar bounding box deteksi makanan di atas salinan gambar asli.
    Mengembalikan nama file gambar yang telah dianotasi (misal 'box_image.jpg').
    """
    try:
        from PIL import Image, ImageDraw, ImageFont
        img = Image.open(image_path)
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        width, height = img.size
        draw = ImageDraw.Draw(img)
        
        # Color palette matching food categories
        colors = {
            'karbohidrat': '#f59e0b', # Yellow
            'protein': '#22c55e',      # Green
            'sayur': '#06b6d4',        # Cyan/Blue
            'buah': '#a855f7',         # Purple
            'minuman': '#f97316'       # Orange
        }
        
        # Tentukan font Arial Windows biar halus, fallback ke default
        font = None
        try:
            font_path = "C:\\Windows\\Fonts\\arial.ttf"
            if os.path.exists(font_path):
                font = ImageFont.truetype(font_path, size=14)
        except Exception:
            pass
        
        has_boxes = False
        for cat, comp in components.items():
            box = comp.get('box_2d')
            nama = comp.get('nama')
            if not box or not nama or len(box) != 4 or box == [0, 0, 0, 0]:
                continue
                
            has_boxes = True
            ymin, xmin, ymax, xmax = box
            
            # Convert 0-1000 normalized to pixel values
            y1 = int(ymin * height / 1000.0)
            x1 = int(xmin * width / 1000.0)
            y2 = int(ymax * height / 1000.0)
            x2 = int(xmax * width / 1000.0)
            
            color = colors.get(cat, '#22c55e')
            
            # Draw rectangle outline
            draw.rectangle([x1, y1, x2, y2], outline=color, width=4)
            
            # Hitung ukuran text untuk background label box secara presisi
            category_prefixes = {
                'karbohidrat': 'Carb',
                'protein': 'Prot',
                'sayur': 'Sayur',
                'buah': 'Buah',
                'minuman': 'Minum'
            }
            prefix = category_prefixes.get(cat, cat.capitalize())
            label_text = f"{prefix}: {nama}"
            if font:
                try:
                    left, top, right, bottom = draw.textbbox((0, 0), label_text, font=font)
                    text_w = right - left
                    text_h = bottom - top
                except Exception:
                    text_w = len(label_text) * 8
                    text_h = 14
            else:
                text_w = len(label_text) * 6
                text_h = 10
                
            pad = 4
            box_h = text_h + pad * 2
            
            # Jika teks label keluar batas atas gambar, taruh di dalam box makanan
            if y1 - box_h > 0:
                text_y = y1 - box_h
            else:
                text_y = y1 + 4
                
            text_x = x1
            # Jika label keluar batas kanan gambar, geser ke kiri
            if text_x + text_w + pad*2 > width:
                text_x = max(0, width - (text_w + pad*2))
                
            # Draw background label box
            draw.rectangle([text_x, text_y, text_x + text_w + pad*2, text_y + box_h], fill=color)
            
            # Draw text di atas background box
            draw.text((text_x + pad, text_y + pad - 1 if font else text_y + pad), label_text, fill='#ffffff', font=font)
            
        if has_boxes:
            dir_name = os.path.dirname(image_path)
            base_name = os.path.basename(image_path)
            annotated_filename = f"box_{base_name}"
            annotated_path = os.path.join(dir_name, annotated_filename)
            img.save(annotated_path)
            return annotated_filename
            
        return None
    except Exception as e:
        print(f"[DRAW BOX ERROR] {e}")
        return None

def get_menu_tidak_sehat(all_menu_dicts, penyakit, preferensi):
    """Fix #7 — Kumpulkan daftar makanan TIDAK SEHAT untuk profil user."""
    tidak_sehat = []
    active_penyakit_list = [p.strip() for p in penyakit.split(',') if p.strip()]

    for kat, items in all_menu_dicts.items():
        for item in items:
            nama = item.get('nama', '')
            added = False
            for p in active_penyakit_list:
                info = get_pantangan_penyakit(p)
                pantangan_list = info.get('pantangan_menu', [])
                alasan = info.get('alasan', '')
                if nama in pantangan_list:
                    tidak_sehat.append({
                        'kategori': kat, 'nama': nama,
                        'alasan': alasan, 'tipe': 'penyakit'
                    })
                    added = True
                    break
            if not added and preferensi == 'vegetarian' and item.get('vegetarian', 1) == 0:
                tidak_sehat.append({
                    'kategori': kat, 'nama': nama,
                    'alasan': 'Mengandung produk hewani — tidak sesuai preferensi vegetarian.',
                    'tipe': 'preferensi'
                })
    return tidak_sehat

SCALE_IDX_CHART = {'BS': 1, 'SK': 2, 'K': 3, 'Sd': 4, 'B': 5, 'SB': 6, 'S': 7}

def generate_kmkk_chart(skor_pakar: dict, skor_akhir: dict) -> str:
    kelas_list   = ['Diet Sehat', 'Energi Tinggi', 'Seimbang']
    pakar_list   = list(skor_pakar.keys())
    colors_pakar = ['#42A5F5', '#FFA726', '#66BB6A']
    color_akhir  = '#E53935'

    x     = np.arange(len(kelas_list))
    width = 0.18
    fig, ax = plt.subplots(figsize=(8, 4))

    for i, (pk, col) in enumerate(zip(pakar_list, colors_pakar)):
        vals = [SCALE_IDX_CHART.get(skor_pakar[pk][k], 1) for k in kelas_list]
        bars = ax.bar(x + i * width, vals, width, label=pk, color=col, alpha=0.85)
        for bar, v in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.05,
                    list(SCALE_IDX_CHART.keys())[v-1], ha='center', va='bottom', fontsize=8)

    vals_akhir = [SCALE_IDX_CHART.get(skor_akhir[k], 1) for k in kelas_list]
    bars_akhir = ax.bar(x + len(pakar_list) * width, vals_akhir, width,
                        label='Pi (OWA)', color=color_akhir, alpha=0.95)
    for bar, v in zip(bars_akhir, vals_akhir):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.05,
                list(SCALE_IDX_CHART.keys())[v-1], ha='center', va='bottom',
                fontsize=9, fontweight='bold', color=color_akhir)

    ax.set_xticks(x + width * 1.5)
    ax.set_xticklabels(kelas_list, fontsize=10)
    ax.set_yticks(range(1, 8))
    ax.set_yticklabels(['BS','SK','K','Sd','B','SB','S'], fontsize=9)
    ax.set_ylim(0, 8.5)
    ax.set_title('Skor KMKK Kualitatif per Pakar & Skor Akhir OWA', fontsize=11, fontweight='bold')
    ax.legend(fontsize=8, loc='upper right')
    ax.grid(axis='y', alpha=0.3)
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')

def generate_ahp_chart(bobot: dict) -> str:
    labels = list(bobot.keys())
    values = [bobot[k] * 100 for k in labels]
    colors = ['#E91E63','#9C27B0','#F44336','#FF9800','#4CAF50','#2196F3']

    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.pie(values, labels=labels, colors=colors,
           autopct='%1.1f%%', startangle=140,
           textprops={'fontsize': 9})
    ax.set_title('Bobot Kriteria AHP', fontsize=12, fontweight='bold')
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')

def save_histori(user_id, user_data, kmkk_result, menu_ids,
                 user_saw_rank, user_combo, top5):
    """Fix #3 & #8 — Simpan histori keputusan ke database."""
    try:
        skor_akhir = kmkk_result['skor_akhir']
        user_item  = next((t for t in top5 if t['label'] == user_combo['label']), None)


        h = HistoriKeputusan(
            user_id             = user_id,
            nama_user           = user_data.get('nama'),
            umur                = user_data.get('umur'),
            aktivitas           = user_data.get('aktivitas_harian'),
            target              = user_data.get('target_kesehatan'),
            kondisi_tubuh       = user_data.get('kondisi_tubuh'),
            kondisi_penyakit    = user_data.get('kondisi_penyakit', 'tidak_ada'),
            waktu               = user_data.get('waktu_aktivitas'),
            preferensi          = user_data.get('preferensi_makanan'),
            kelas_kmkk          = kmkk_result['kelas_kmkk'],
            skor_owa_diet       = skor_akhir.get('Diet Sehat', '-'),
            skor_owa_energi     = skor_akhir.get('Energi Tinggi', '-'),
            skor_owa_seimbang   = skor_akhir.get('Seimbang', '-'),
            nasi_pilihan        = user_combo.get('nasi', '-'),
            lauk_pilihan        = user_combo.get('lauk', '-'),
            sayur_pilihan       = user_combo.get('sayur', '-'),
            buah_pilihan        = user_combo.get('buah', '-'),
            minuman_pilihan     = user_combo.get('minuman', '-'),
            ranking_saw         = user_saw_rank if isinstance(user_saw_rank, int) else None,
            skor_saw            = user_item['skor_saw']   if user_item else None,
            skor_final          = user_item['skor_final'] if user_item else None,
            risk_level          = user_item['risk_level'] if user_item else None,
            rekomendasi_terbaik = top5[0]['label']        if top5 else None,
            skor_rekomendasi    = top5[0]['skor_final']   if top5 else None,
            berat_badan         = float(user_data.get('berat_badan', 60.0)),
            tinggi_badan        = float(user_data.get('tinggi_badan', 165.0)),
            jenis_kelamin       = user_data.get('jenis_kelamin', 'L'),
            foto_makanan        = user_data.get('foto_makanan', None),
            hasil_deteksi_makanan = user_data.get('hasil_deteksi_makanan', None),
        )
        db.session.add(h)
        db.session.commit()
        return h.id
    except Exception as e:
        db.session.rollback()
        print(f"[HISTORI ERROR] {e}")
        return None

# ============================================================
# ROUTES
# ============================================================

def cari_nutrisi_local(nama_makanan):
    """
    Mencari nutrisi makanan berdasarkan pencarian string di nutrition.csv.
    """
    try:
        csv_path = os.path.join(os.path.dirname(__file__), 'datasets', 'nutrition.csv')
        if not os.path.exists(csv_path):
            print(f"[SEARCH ERROR] File {csv_path} tidak ditemukan")
            return None
        df = pd.read_csv(csv_path)
        
        # Bersihkan spasi dan konversi ke lowercase untuk pencarian
        df['name_lower'] = df['name'].astype(str).str.lower().str.strip()
        search_term = nama_makanan.lower().strip()
        
        # 1. Cari exact match
        match = df[df['name_lower'] == search_term]
        
        # 2. Jika tidak ada, cari yang mengandung kata kunci
        if match.empty:
            match = df[df['name_lower'].str.contains(search_term, na=False)]
            
        # 3. Jika masih tidak ada, coba split kata kunci dan cari parsial kata pertama
        if match.empty and ' ' in search_term:
            first_word = search_term.split(' ')[0]
            if len(first_word) > 2: # Hanya jika kata cukup panjang
                match = df[df['name_lower'].str.contains(first_word, na=False)]

        if not match.empty:
            row = match.iloc[0]
            return {
                'id': int(row['id']),
                'name': str(row['name']),
                'calories': float(row['calories']),
                'proteins': float(row['proteins']),
                'fat': float(row['fat']),
                'carbohydrate': float(row['carbohydrate']),
                'image': str(row['image'])
            }
        return None
    except Exception as e:
        print(f"[SEARCH NUTRISI ERROR] {e}")
        return None


@app.route('/')
def dashboard():
    return render_template('dashboard.html')


@app.route('/deteksi-citra', methods=['GET', 'POST'])
def deteksi_citra():
    if request.method == 'POST':
        if 'gambar' not in request.files:
            return render_template('deteksi_citra.html', error='Tidak ada file yang diunggah')
        file = request.files['gambar']
        if file.filename == '':
            return render_template('deteksi_citra.html', error='Nama file kosong')
            
        if file:
            filename = file.filename
            import uuid
            unique_filename = f"{uuid.uuid4()}_{filename}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
            file.save(filepath)
            
            # Panggil Gemini API untuk deteksi makanan (Mengembalikan JSON)
            hasil = deteksi_makanan(filepath)
            
            if hasil.startswith("Error"):
                return render_template('deteksi_citra.html', error=hasil)
                
            import json
            try:
                detected_json = json.loads(hasil)
            except Exception as parse_err:
                print(f"[JSON PARSE ERROR] {parse_err}. Menggunakan fallback mock gizi.")
                from models.vision_service import deteksi_makanan as get_mock_food_json
                detected_json = json.loads(get_mock_food_json(filepath))
                
            # Proses gizi aktual untuk setiap komponen
            resolved_components = {}
            total_nutrisi = {
                'kalori': 0.0,
                'protein': 0.0,
                'lemak': 0.0,
                'karbohidrat': 0.0,
                'serat': 0.0
            }
            
            categories = ['karbohidrat', 'protein', 'sayur', 'buah', 'minuman']
            for cat in categories:
                comp = detected_json.get(cat, {})
                if not comp:
                    comp = {"nama": "", "perkiraan_gram": 0, "perkiraan_ml": 0}
                    
                nama = comp.get('nama', '').strip()
                gram = float(comp.get('perkiraan_gram', 0) if cat != 'minuman' else comp.get('perkiraan_ml', 0))
                
                if nama and gram > 0:
                    gizi_base = cari_gizi_aktual(nama, cat)
                    
                    scale_factor = gram / 100.0
                    calories_scaled = round(gizi_base['calories'] * scale_factor, 1)
                    proteins_scaled = round(gizi_base['proteins'] * scale_factor, 1)
                    fat_scaled = round(gizi_base['fat'] * scale_factor, 1)
                    carbs_scaled = round(gizi_base['carbohydrate'] * scale_factor, 1)
                    fiber_scaled = round(gizi_base['fiber'] * scale_factor, 1)
                    
                    resolved_components[cat] = {
                        'nama': nama,
                        'porsi': gram,
                        'satuan': 'ml' if cat == 'minuman' else 'g',
                        'kalori': calories_scaled,
                        'protein': proteins_scaled,
                        'lemak': fat_scaled,
                        'karbohidrat': carbs_scaled,
                        'serat': fiber_scaled,
                        'confidence': comp.get('confidence', 90),
                        'box_2d': comp.get('box_2d', [0, 0, 0, 0])
                    }
                    
                    total_nutrisi['kalori'] += calories_scaled
                    total_nutrisi['protein'] += proteins_scaled
                    total_nutrisi['lemak'] += fat_scaled
                    total_nutrisi['karbohidrat'] += carbs_scaled
                    total_nutrisi['serat'] += fiber_scaled
                else:
                    resolved_components[cat] = {
                        'nama': '',
                        'porsi': 0,
                        'satuan': 'ml' if cat == 'minuman' else 'g',
                        'kalori': 0.0,
                        'protein': 0.0,
                        'lemak': 0.0,
                        'karbohidrat': 0.0,
                        'serat': 0.0,
                        'confidence': 0,
                        'box_2d': [0, 0, 0, 0]
                    }
            
            # Bulatkan total nutrisi
            for key in total_nutrisi:
                total_nutrisi[key] = round(total_nutrisi[key], 1)
                
            # Draw bounding boxes
            annotated_filename = draw_bounding_boxes(filepath, resolved_components)
            if annotated_filename:
                session['foto_makanan_annotated'] = annotated_filename
                foto_url_annotated = url_for('static', filename=f'uploads/{annotated_filename}')
            else:
                session['foto_makanan_annotated'] = None
                foto_url_annotated = None
                
            foto_url = url_for('static', filename=f'uploads/{unique_filename}')
            hasil_nama = ", ".join([v['nama'] for v in resolved_components.values() if v['nama']])
            
            # Simpan hasil deteksi ke session agar bisa terintegrasi dengan SPK jika user ingin melanjutkannya
            session['foto_makanan'] = unique_filename
            session['hasil_deteksi_makanan'] = hasil_nama
            session['detected_food_components'] = resolved_components
            session['detected_food_total_nutrisi'] = total_nutrisi
            session.modified = True
            
            return render_template('deteksi_citra.html', 
                                   hasil_deteksi=hasil_nama if hasil_nama else "Tidak terdeteksi", 
                                   components=resolved_components,
                                   total_nutrisi=total_nutrisi,
                                   foto_url=foto_url,
                                   foto_url_annotated=foto_url_annotated)
                                   
    return render_template('deteksi_citra.html')


@app.route('/chatbot')
def chatbot():
    return render_template('chatbot.html')


@app.route('/api/chat', methods=['POST'])
def api_chat():
    data = request.json or {}
    message = data.get('message', '')
    history = data.get('history', [])
    
    if not message:
        return jsonify({'error': 'Pesan kosong'}), 400
        
    reply = tanya_chatbot(message, history)
    
    # Parse RECOMMENDED_MENUS
    recommended_menus = []
    import re
    match = re.search(r'RECOMMENDED_MENUS:\s*\[(.*?)\]', reply)
    if match:
        menu_names = [name.strip() for name in match.group(1).split(',') if name.strip()]
        # Hapus baris RECOMMENDED_MENUS dari reply agar tidak tampil ke user
        reply = re.sub(r'RECOMMENDED_MENUS:\s*\[.*?\]', '', reply).strip()
        
        # Query database untuk menu yang cocok
        for name in menu_names:
            menu_data = None
            # Cari di Nasi, Lauk, Sayur, Buah, Minuman
            for model in [MenuNasi, MenuLauk, MenuSayur, MenuBuah, MenuMinuman]:
                item = model.query.filter(model.nama.like(f"%{name}%")).first()
                if item:
                    menu_data = {
                        'id': item.id,
                        'nama': item.nama,
                        'kalori': item.kalori,
                        'protein': item.protein,
                        'lemak': item.lemak,
                        'karbohidrat': item.karbohidrat,
                        'serat': item.serat,
                        'vitamin': item.vitamin,
                        'category': model.__tablename__.replace('menu_', '')
                    }
                    break
            if menu_data:
                recommended_menus.append(menu_data)
                
    return jsonify({
        'reply': reply,
        'recommended_menus': recommended_menus
    })


@app.route('/api/chat-upload', methods=['POST'])
def api_chat_upload():
    if 'gambar' not in request.files:
        return jsonify({'error': 'Tidak ada file gambar'}), 400
    file = request.files['gambar']
    if file.filename == '':
        return jsonify({'error': 'Nama file kosong'}), 400
        
    try:
        import uuid
        filename = file.filename
        unique_filename = f"{uuid.uuid4()}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(filepath)
        
        # Panggil Gemini API untuk deteksi makanan
        hasil = deteksi_makanan(filepath)
        if hasil.startswith("Error"):
            return jsonify({'error': hasil}), 500
            
        import json
        try:
            detected_json = json.loads(hasil)
        except Exception as parse_err:
            print(f"[JSON PARSE ERROR] {parse_err}. Menggunakan mock gizi.")
            from models.vision_service import deteksi_makanan as get_mock_food_json
            detected_json = json.loads(get_mock_food_json(filepath))
            
        # Proses gizi aktual untuk setiap komponen
        resolved_components = {}
        total_nutrisi = {
            'kalori': 0.0,
            'protein': 0.0,
            'lemak': 0.0,
            'karbohidrat': 0.0,
            'serat': 0.0
        }
        
        categories = ['karbohidrat', 'protein', 'sayur', 'buah', 'minuman']
        for cat in categories:
            comp = detected_json.get(cat, {})
            if not comp:
                comp = {"nama": "", "perkiraan_gram": 0, "perkiraan_ml": 0}
                
            nama = comp.get('nama', '').strip()
            gram = float(comp.get('perkiraan_gram', 0) if cat != 'minuman' else comp.get('perkiraan_ml', 0))
            
            if nama and gram > 0:
                gizi_base = cari_gizi_aktual(nama, cat)
                
                scale_factor = gram / 100.0
                calories_scaled = round(gizi_base['calories'] * scale_factor, 1)
                proteins_scaled = round(gizi_base['proteins'] * scale_factor, 1)
                fat_scaled = round(gizi_base['fat'] * scale_factor, 1)
                carbs_scaled = round(gizi_base['carbohydrate'] * scale_factor, 1)
                fiber_scaled = round(gizi_base['fiber'] * scale_factor, 1)
                
                resolved_components[cat] = {
                    'nama': nama,
                    'porsi': gram,
                    'satuan': 'ml' if cat == 'minuman' else 'g',
                    'kalori': calories_scaled,
                    'protein': proteins_scaled,
                    'lemak': fat_scaled,
                    'karbohidrat': carbs_scaled,
                    'serat': fiber_scaled,
                    'confidence': comp.get('confidence', 90),
                    'box_2d': comp.get('box_2d', [0, 0, 0, 0])
                }
                
                total_nutrisi['kalori'] += calories_scaled
                total_nutrisi['protein'] += proteins_scaled
                total_nutrisi['lemak'] += fat_scaled
                total_nutrisi['karbohidrat'] += carbs_scaled
                total_nutrisi['serat'] += fiber_scaled
            else:
                resolved_components[cat] = {
                    'nama': '',
                    'porsi': 0,
                    'satuan': 'ml' if cat == 'minuman' else 'g',
                    'kalori': 0.0,
                    'protein': 0.0,
                    'lemak': 0.0,
                    'karbohidrat': 0.0,
                    'serat': 0.0,
                    'confidence': 0,
                    'box_2d': [0, 0, 0, 0]
                }
                
        # Bulatkan total nutrisi
        for key in total_nutrisi:
            total_nutrisi[key] = round(total_nutrisi[key], 1)
            
        # Bounding box
        annotated_filename = draw_bounding_boxes(filepath, resolved_components)
        foto_url = url_for('static', filename=f'uploads/{unique_filename}')
        foto_url_annotated = url_for('static', filename=f'uploads/{annotated_filename}') if annotated_filename else None
        
        # Simpan ke session
        session['foto_makanan'] = unique_filename
        session['foto_makanan_annotated'] = annotated_filename
        session['hasil_deteksi_makanan'] = ", ".join([v['nama'] for v in resolved_components.values() if v['nama']])
        session['detected_food_components'] = resolved_components
        session['detected_food_total_nutrisi'] = total_nutrisi
        
        if 'user_data' in session:
            session['user_data']['foto_makanan'] = unique_filename
            session['user_data']['hasil_deteksi_makanan'] = session['hasil_deteksi_makanan']
        session.modified = True
        
        # Buat deskripsi teks analisis dari AI untuk chat
        komponen_teks = []
        for cat, val in resolved_components.items():
            if val['nama']:
                komponen_teks.append(f"- **{cat.capitalize()}**: {val['nama']} ({val['porsi']}{val['satuan']}) — {val['kalori']} kkal, P: {val['protein']}g, K: {val['karbohidrat']}g, L: {val['lemak']}g")
        
        teks_deskripsi = "Saya telah menganalisis foto makanan yang Anda unggah. Berikut detail komponen nutrisinya:\n\n"
        if komponen_teks:
            teks_deskripsi += "\n".join(komponen_teks)
        else:
            teks_deskripsi += "Tidak ada komponen makanan gizi utama yang terdeteksi dengan jelas."
            
        return jsonify({
            'success': True,
            'foto_url': foto_url,
            'foto_url_annotated': foto_url_annotated,
            'components': resolved_components,
            'total_nutrisi': total_nutrisi,
            'description': teks_deskripsi
        })
        
    except Exception as e:
        print(f"[API CHAT UPLOAD ERROR] {e}")
        return jsonify({'error': str(e)}), 500


@app.before_request
def before_request():
    try:
        from models.kmkk_model import PANTANGAN_PENYAKIT
        from flask import session
        custom_diseases = session.get('custom_diseases', {})
        for k, v in custom_diseases.items():
            PANTANGAN_PENYAKIT[k] = v
    except Exception as e:
        print(f"[MERGE CUSTOM DISEASES ERROR] {e}")


@app.route('/api/get-pantangan-kustom', methods=['POST'])
def api_get_pantangan_kustom():
    try:
        data = request.json or {}
        disease_name = data.get('disease', '').strip()
        if not disease_name:
            return jsonify({'error': 'Nama penyakit kosong'}), 400
            
        from models.chatbot_service import get_custom_disease_restrictions
        result = get_custom_disease_restrictions(disease_name)
        
        # Buat slug untuk key di PANTANGAN_PENYAKIT
        import re
        slug = re.sub(r'[^a-z0-9]+', '_', disease_name.lower()).strip('_')
        if not slug:
            slug = 'penyakit_kustom'
            
        # Simpan ke session
        if 'custom_diseases' not in session:
            session['custom_diseases'] = {}
            
        # Simpan detailnya
        session['custom_diseases'][slug] = result
        session.modified = True
        
        return jsonify({
            'success': True,
            'key': slug,
            'data': result
        })
    except Exception as e:
        print(f"[API PANTANGAN KUSTOM ERROR] {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/form-user', methods=['GET', 'POST'])
def form_user():
    if request.method == 'POST':
        penyakit_list = request.form.getlist('kondisi_penyakit')
        penyakit_kustom = request.form.get('penyakit_kustom', '').strip()
        
        # Jika ada penyakit kustom
        if penyakit_kustom:
            from models.chatbot_service import get_custom_disease_restrictions
            import re
            
            # Buat slug untuk key di PANTANGAN_PENYAKIT
            slug = re.sub(r'[^a-z0-9]+', '_', penyakit_kustom.lower()).strip('_')
            if not slug:
                slug = 'penyakit_kustom'
                
            try:
                result = get_custom_disease_restrictions(penyakit_kustom)
                if 'custom_diseases' not in session:
                    session['custom_diseases'] = {}
                session['custom_diseases'][slug] = result
                session.modified = True
                penyakit_list.append(slug)
            except Exception as e:
                print(f"[AI CUSTOM DISEASE ERROR] {e}")
                
        if not penyakit_list or 'tidak_ada' in penyakit_list:
            penyakit_str = 'tidak_ada'
        else:
            penyakit_list = [p for p in penyakit_list if p and p != 'tidak_ada']
            penyakit_str = ','.join(penyakit_list) if penyakit_list else 'tidak_ada'

        user_data = {
            'nama':               request.form.get('nama'),
            'umur':               int(request.form.get('umur', 25)),
            'berat_badan':        float(request.form.get('berat_badan', 60.0)),
            'tinggi_badan':       float(request.form.get('tinggi_badan', 165.0)),
            'jenis_kelamin':      request.form.get('jenis_kelamin', 'L'),
            'aktivitas_harian':   request.form.get('aktivitas_harian'),
            'target_kesehatan':   request.form.get('target_kesehatan'),
            'kondisi_tubuh':      request.form.get('kondisi_tubuh'),
            'kondisi_penyakit':   penyakit_str,
            'waktu_aktivitas':    request.form.get('waktu_aktivitas'),
            'preferensi_makanan': request.form.get('preferensi_makanan'),
            'foto_makanan':       session.get('foto_makanan', None),
            'hasil_deteksi_makanan': session.get('hasil_deteksi_makanan', None)
        }
        session['user_data'] = user_data
        return redirect(url_for('form_menu'))
    return render_template('form_user.html')


@app.route('/form-menu', methods=['GET', 'POST'])
def form_menu():
    if 'user_data' not in session:
        return redirect(url_for('form_user'))

    user_data  = session['user_data']
    penyakit   = user_data.get('kondisi_penyakit', 'tidak_ada')
    preferensi = user_data.get('preferensi_makanan', 'semua')

    # ✅ DROPDOWN — tampilkan SEMUA menu (termasuk pantangan)
    # tapi tandai mana yang pantangan biar user tau
    def to_dict_list(query_result):
        pantangan_nama = get_pantangan_penyakit(penyakit).get('pantangan_menu', [])
        result = []
        for item in query_result:
            d = row_to_dict(item)
            # Filter vegetarian tetap jalan
            if preferensi == 'vegetarian' and d.get('vegetarian', 1) == 0:
                continue
            # Tandai pantangan tapi JANGAN hapus
            d['is_pantangan'] = d.get('nama') in pantangan_nama
            result.append(d)
        return result

    nasi_list    = to_dict_list(MenuNasi.query.all())
    lauk_list    = to_dict_list(MenuLauk.query.all())
    sayur_list   = to_dict_list(MenuSayur.query.all())
    buah_list    = to_dict_list(MenuBuah.query.all())
    minuman_list = to_dict_list(MenuMinuman.query.all())

    pantangan_info = get_pantangan_penyakit(penyakit)

    if request.method == 'POST':
        session['menu_ids'] = {
            'nasi_id':    int(request.form.get('nasi_id')),
            'lauk_id':    int(request.form.get('lauk_id')),
            'sayur_id':   int(request.form.get('sayur_id')),
            'buah_id':    int(request.form.get('buah_id')),
            'minuman_id': int(request.form.get('minuman_id')),
        }
        return redirect(url_for('hasil'))

    return render_template('form_menu.html',
                           nasi_list=nasi_list, lauk_list=lauk_list,
                           sayur_list=sayur_list, buah_list=buah_list,
                           minuman_list=minuman_list,
                           pantangan_info=pantangan_info,
                           penyakit=penyakit)


@app.route('/hasil')
def hasil():
    if 'user_data' not in session or 'menu_ids' not in session:
        return redirect(url_for('form_user'))

    user_data = session['user_data']
    menu_ids  = session['menu_ids']
    penyakit   = user_data.get('kondisi_penyakit', 'tidak_ada')
    preferensi = user_data.get('preferensi_makanan', 'semua')

    # ── STEP 1: KMKK (Rule-based Bayes) ───────────────────────
    kmkk_result = kmkk_classify(user_data)
    kelas_kmkk  = kmkk_result['kelas_kmkk']
    skor_akhir  = kmkk_result['skor_akhir']
    skor_pakar  = kmkk_result['skor_pakar']
    detail_mm   = kmkk_result['detail_minimax']
    detail_owa  = kmkk_result['detail_owa']
    Q_func      = kmkk_result['Q_func']
    bobot_kr    = kmkk_result['bobot_kriteria']
    chart_kmkk  = generate_kmkk_chart(skor_pakar, skor_akhir)
    makna_ts    = get_makna_tidak_sehat(user_data, kelas_kmkk)

    # ── STEP 1.1: Random Forest (Data Driven) ─────────────────
    berat_badan = float(user_data.get('berat_badan', 60.0))
    tinggi_badan = float(user_data.get('tinggi_badan', 165.0))
    jenis_kelamin = user_data.get('jenis_kelamin', 'L')
    
    try:
        from models.random_forest_model import predict_nutrition_needs
        rf_result = predict_nutrition_needs(
            umur=int(user_data['umur']),
            berat=berat_badan,
            tinggi=tinggi_badan,
            jenis_kelamin=jenis_kelamin,
            aktivitas=user_data['aktivitas_harian'],
            target=user_data['target_kesehatan']
        )
        kelas_rf = rf_result['kategori_gizi']
        kalori_rf = rf_result['kalori_sarapan_kkal']
    except Exception as rf_err:
        print(f"[RF PREDICT ERROR] {rf_err}")
        kelas_rf = kelas_kmkk
        kalori_rf = 500.0
        rf_result = None

    # ── STEP 2: AHP (Model-Driven) ────────────────────────────
    # Gunakan hasil dari Random Forest (kelas_rf) untuk AHP pembobotan kriteria
    ahp_result = compute_ahp(kelas_rf)
    bobot      = ahp_result['bobot']
    cr         = ahp_result['cr']
    chart_ahp  = generate_ahp_chart(bobot)

    # ── STEP 3: TOPSIS (Model-Driven) ─────────────────────────
    all_nasi    = [row_to_dict(r) for r in MenuNasi.query.all()]
    all_lauk    = [row_to_dict(r) for r in MenuLauk.query.all()]
    all_sayur   = [row_to_dict(r) for r in MenuSayur.query.all()]
    all_buah    = [row_to_dict(r) for r in MenuBuah.query.all()]
    all_minuman = [row_to_dict(r) for r in MenuMinuman.query.all()]

    all_menu_dicts = {
        'Nasi': all_nasi, 'Lauk': all_lauk, 'Sayur': all_sayur,
        'Buah': all_buah, 'Minuman': all_minuman
    }
    menu_tidak_sehat = get_menu_tidak_sehat(all_menu_dicts, penyakit, preferensi)

    sel_nasi    = MenuNasi.query.get(menu_ids['nasi_id'])
    sel_lauk    = MenuLauk.query.get(menu_ids['lauk_id'])
    sel_sayur   = MenuSayur.query.get(menu_ids['sayur_id'])
    sel_buah    = MenuBuah.query.get(menu_ids['buah_id'])
    sel_minuman = MenuMinuman.query.get(menu_ids['minuman_id'])

    if not all([sel_nasi, sel_lauk, sel_sayur, sel_buah, sel_minuman]):
        return redirect(url_for('form_menu'))

    sel_nasi_d    = row_to_dict(sel_nasi)
    sel_lauk_d    = row_to_dict(sel_lauk)
    sel_sayur_d   = row_to_dict(sel_sayur)
    sel_buah_d    = row_to_dict(sel_buah)
    sel_minuman_d = row_to_dict(sel_minuman)

    def filt(lst):
        pantangan_nama = get_pantangan_penyakit(penyakit).get('pantangan_menu', [])
        active_penyakit_list = [p.strip() for p in penyakit.split(',') if p.strip()]
        return [i for i in lst if
                (preferensi != 'vegetarian' or i.get('vegetarian', 1) == 1) and
                (penyakit == 'tidak_ada' or not any(p in [t.strip() for t in i.get('tag_penyakit', '').split(',')] for p in active_penyakit_list)) and
                i.get('nama') not in pantangan_nama]

    # Ambil top N terbaik dari masing-masing kategori berdasarkan bobot AHP agar kombinasi tidak meledak
    top_nasi = get_top_individual_items(filt(all_nasi), bobot, top_n=5)
    top_lauk = get_top_individual_items(filt(all_lauk), bobot, top_n=4)
    top_sayur = get_top_individual_items(filt(all_sayur), bobot, top_n=5)
    top_buah = get_top_individual_items(filt(all_buah), bobot, top_n=5)
    top_minuman = get_top_individual_items(filt(all_minuman), bobot, top_n=4)

    combos = build_combinations(
        top_nasi, top_lauk, top_sayur,
        top_buah, top_minuman
    )
    user_combo = single_combination(sel_nasi_d, sel_lauk_d, sel_sayur_d, sel_buah_d, sel_minuman_d)
    if not any(c['label'] == user_combo['label'] for c in combos):
        combos.append(user_combo)

    # Perangkingan dengan TOPSIS
    from models.topsis_model import rank_menus_topsis
    topsis_ranked = rank_menus_topsis(combos, bobot)

    log_pipeline(kelas_rf, bobot, topsis_ranked, user_data)
    pipeline_summary = get_pipeline_summary(kelas_rf, bobot, topsis_ranked)

    # ── STEP 4: Bayes Evaluation ──────────────────────────────
    # Evaluasi Bayes menggunakan matriks keputusan TOPSIS
    top5 = bayes_evaluate(topsis_ranked, kelas_rf, top_n=5)

    user_saw_rank = next(
        (i['ranking'] for i in topsis_ranked if i['label'] == user_combo['label']), '-'
    )
    user_top5_item = next((t for t in top5 if t['label'] == user_combo['label']), None)

    # Hitung target gizi dinamis & indikator untuk chosen user_combo
    def get_macro_targets(kalori, kelas):
        if kelas == 'Diet Sehat':
            p_pct, f_pct, c_pct = 0.25, 0.20, 0.55
        elif kelas == 'Energi Tinggi':
            p_pct, f_pct, c_pct = 0.15, 0.30, 0.55
        else: # Seimbang
            p_pct, f_pct, c_pct = 0.20, 0.25, 0.55
            
        return {
            'protein': round((kalori * p_pct) / 4.0, 1),
            'fat': round((kalori * f_pct) / 9.0, 1),
            'carbohydrate': round((kalori * c_pct) / 4.0, 1),
            'calories': round(kalori, 1)
        }
        
    macro_targets = get_macro_targets(kalori_rf, kelas_rf)
    actual_nutrisi = user_combo.get('nutrisi')
    if not actual_nutrisi:
        actual_nutrisi = {
            'kalori': user_combo.get('kalori', 0.0),
            'protein': user_combo.get('protein', 0.0),
            'lemak': user_combo.get('lemak', 0.0),
            'karbohidrat': user_combo.get('karbohidrat', 0.0),
            'serat': user_combo.get('serat', 0.0),
            'vitamin': user_combo.get('vitamin', 0.0)
        }
    
    pct_cal = round((actual_nutrisi['kalori'] / macro_targets['calories'] * 100), 1) if macro_targets['calories'] > 0 else 0
    pct_prot = round((actual_nutrisi['protein'] / macro_targets['protein'] * 100), 1) if macro_targets['protein'] > 0 else 0
    pct_fat = round((actual_nutrisi['lemak'] / macro_targets['fat'] * 100), 1) if macro_targets['fat'] > 0 else 0
    pct_carb = round((actual_nutrisi['karbohidrat'] / macro_targets['carbohydrate'] * 100), 1) if macro_targets['carbohydrate'] > 0 else 0
    
    # Hitung status indikator warna
    if pct_cal < 80:
        status_cal = {'label': 'Kurang', 'color': 'info', 'badge': '🟦'}
    elif pct_cal <= 120:
        status_cal = {'label': 'Sesuai', 'color': 'success', 'badge': '🟩'}
    else:
        status_cal = {'label': 'Berlebih', 'color': 'danger', 'badge': '🟥'}
        
    if pct_prot < 80:
        status_prot = {'label': 'Kurang', 'color': 'warning', 'badge': '🟨'}
    else:
        status_prot = {'label': 'Cukup', 'color': 'success', 'badge': '🟩'}
        
    if pct_carb < 80:
        status_carb = {'label': 'Kurang', 'color': 'info', 'badge': '🟦'}
    elif pct_carb <= 120:
        status_carb = {'label': 'Sesuai', 'color': 'warning', 'badge': '🟨'}
    else:
        status_carb = {'label': 'Berlebih', 'color': 'danger', 'badge': '🟥'}
        
    if pct_fat <= 100:
        status_fat = {'label': 'Sesuai', 'color': 'success', 'badge': '🟩'}
    elif pct_fat <= 120:
        status_fat = {'label': 'Mendekati Batas', 'color': 'warning', 'badge': '🟨'}
    else:
        status_fat = {'label': 'Berlebih', 'color': 'danger', 'badge': '🟥'}
        
    if actual_nutrisi['serat'] >= 3.0:
        status_fiber = {'label': 'Cukup', 'color': 'info', 'badge': '🟦'}
    else:
        status_fiber = {'label': 'Kurang', 'color': 'warning', 'badge': '🟨'}

    # ── STEP 3.5: BMI, components, and conflict flags (for template compatibility with hasil_foto) ──
    tb_m = tinggi_badan / 100.0
    bmi = round(berat_badan / (tb_m ** 2), 1)
    if bmi < 18.5:
        bmi_status = "Kurus (Underweight)"
        bmi_color = "warning"
    elif 18.5 <= bmi < 25.0:
        bmi_status = "Normal"
        bmi_color = "success"
    elif 25.0 <= bmi < 30.0:
        bmi_status = "Gemuk (Overweight)"
        bmi_color = "warning"
    else:
        bmi_status = "Obesitas (Obese)"
        bmi_color = "danger"

    components = {
        'karbohidrat': {
            'nama': sel_nasi_d.get('nama', ''),
            'porsi': 100,
            'satuan': 'g',
            'kalori': sel_nasi_d.get('kalori', 0),
            'protein': sel_nasi_d.get('protein', 0),
            'lemak': sel_nasi_d.get('lemak', 0),
            'karbohidrat': sel_nasi_d.get('karbohidrat', 0),
            'serat': sel_nasi_d.get('serat', 0),
            'confidence': 100
        },
        'protein': {
            'nama': sel_lauk_d.get('nama', ''),
            'porsi': 100,
            'satuan': 'g',
            'kalori': sel_lauk_d.get('kalori', 0),
            'protein': sel_lauk_d.get('protein', 0),
            'lemak': sel_lauk_d.get('lemak', 0),
            'karbohidrat': sel_lauk_d.get('karbohidrat', 0),
            'serat': sel_lauk_d.get('serat', 0),
            'confidence': 100
        },
        'sayur': {
            'nama': sel_sayur_d.get('nama', ''),
            'porsi': 100,
            'satuan': 'g',
            'kalori': sel_sayur_d.get('kalori', 0),
            'protein': sel_sayur_d.get('protein', 0),
            'lemak': sel_sayur_d.get('lemak', 0),
            'karbohidrat': sel_sayur_d.get('karbohidrat', 0),
            'serat': sel_sayur_d.get('serat', 0),
            'confidence': 100
        },
        'buah': {
            'nama': sel_buah_d.get('nama', ''),
            'porsi': 100,
            'satuan': 'g',
            'kalori': sel_buah_d.get('kalori', 0),
            'protein': sel_buah_d.get('protein', 0),
            'lemak': sel_buah_d.get('lemak', 0),
            'karbohidrat': sel_buah_d.get('karbohidrat', 0),
            'serat': sel_buah_d.get('serat', 0),
            'confidence': 100
        },
        'minuman': {
            'nama': sel_minuman_d.get('nama', ''),
            'porsi': 150,
            'satuan': 'ml',
            'kalori': sel_minuman_d.get('kalori', 0),
            'protein': sel_minuman_d.get('protein', 0),
            'lemak': sel_minuman_d.get('lemak', 0),
            'karbohidrat': sel_minuman_d.get('karbohidrat', 0),
            'serat': sel_minuman_d.get('serat', 0),
            'confidence': 100
        }
    }

    pantangan_info = get_pantangan_penyakit(penyakit)
    pantangan_menu = pantangan_info.get('pantangan_menu', [])
    alasan_pantangan = pantangan_info.get('alasan', '')
    
    is_pantangan = False
    pantangan_items = []
    for cat, comp in components.items():
        c_name = comp.get('nama', '')
        if not c_name:
            continue
        for p in pantangan_menu:
            if p.lower() in c_name.lower():
                is_pantangan = True
                pantangan_items.append(f"{c_name} ({cat})")
                break
            
    is_vegetarian_conflict = False
    veg_conflict_items = []
    non_veg_keywords = ['ayam', 'daging', 'sapi', 'babi', 'ikan', 'bebek', 'telur', 'bakso', 'rendang', 'sate', 'rawon', 'pempek']
    if preferensi == 'vegetarian':
        for cat, comp in components.items():
            c_name = comp.get('nama', '')
            if not c_name:
                continue
            for kw in non_veg_keywords:
                if kw in c_name.lower():
                    is_vegetarian_conflict = True
                    veg_conflict_items.append(f"{c_name} ({cat})")
                    break

    hasil_deteksi_makanan = ", ".join([v['nama'] for v in components.values() if v['nama']])

    has_fruit = bool(sel_buah_d.get('nama') and sel_buah_d.get('nama') != '-')
    status_vit = {'label': 'Tinggi' if has_fruit else 'Kurang', 'color': 'secondary' if has_fruit else 'light', 'badge': '🟪' if has_fruit else '⬜'}

    # Simpan ke tabel 'users' & 'histori_keputusan' di DB
    try:
        new_user = User(
            nama               = user_data['nama'],
            umur               = int(user_data['umur']),
            aktivitas_harian   = user_data['aktivitas_harian'],
            target_kesehatan   = user_data['target_kesehatan'],
            kondisi_tubuh      = user_data['kondisi_tubuh'],
            kondisi_penyakit   = user_data.get('kondisi_penyakit', 'tidak_ada'),
            waktu_aktivitas    = user_data['waktu_aktivitas'],
            preferensi_makanan = user_data['preferensi_makanan'],
            berat_badan        = berat_badan,
            tinggi_badan       = tinggi_badan,
            jenis_kelamin      = jenis_kelamin,
            foto_makanan       = user_data.get('foto_makanan'),
            hasil_deteksi_makanan = user_data.get('hasil_deteksi_makanan')
        )
        db.session.add(new_user)
        db.session.commit()
        user_id = new_user.id
        
        # Temp update kmkk_result kelas_kmkk agar tersimpan kelas dari Random Forest
        kmkk_result_save = kmkk_result.copy()
        kmkk_result_save['kelas_kmkk'] = kelas_rf
        
        save_histori(user_id, user_data, kmkk_result_save, menu_ids,
                      user_saw_rank, user_combo, top5)
    except Exception as e:
        db.session.rollback()
        print(f"[DB SAVE ERROR] {e}")

    # Tentukan gambar ilustrasi dinamis berdasarkan lauk/nasi terpilih
    selected_menu_lower = hasil_deteksi_makanan.lower()
    illustration_image = 'hero_breakfast.png'
    if 'bubur' in selected_menu_lower:
        illustration_image = 'food_bubur_ayam.png'
    elif 'goreng' in selected_menu_lower:
        illustration_image = 'food_nasi_goreng.png'
    elif 'oatmeal' in selected_menu_lower or 'sereal' in selected_menu_lower:
        illustration_image = 'food_oatmeal.png'
    elif 'omelet' in selected_menu_lower or 'ceplok' in selected_menu_lower:
        illustration_image = 'food_omelet.png'
    elif 'pancake' in selected_menu_lower or 'roti' in selected_menu_lower or 'sandwich' in selected_menu_lower:
        illustration_image = 'food_pancake.png'
    elif 'smoothie' in selected_menu_lower or 'susu' in selected_menu_lower or 'jus' in selected_menu_lower:
        illustration_image = 'food_green_smoothie.png'
    elif any(x in selected_menu_lower for x in ['sapi', 'daging', 'kambing', 'rendang', 'bakso']):
        illustration_image = 'food_daging.png'
    elif any(x in selected_menu_lower for x in ['ayam', 'bebek', 'opor ayam']):
        illustration_image = 'food_ayam.png'
    elif any(x in selected_menu_lower for x in ['ikan', 'lele', 'tuna', 'udang', 'cumi', 'pempek', 'seafood']):
        illustration_image = 'food_ikan.png'
    elif any(x in selected_menu_lower for x in ['tahu', 'tempe', 'bacem']):
        illustration_image = 'food_tahu_tempe.png'
    elif 'telur' in selected_menu_lower or 'dadar' in selected_menu_lower:
        illustration_image = 'food_omelet.png'

    return render_template('hasil.html',
        illustration_image = illustration_image,
        user_data        = user_data,
        kelas_kmkk       = kelas_kmkk,
        kelas_rf         = kelas_rf,
        kalori_rf        = kalori_rf,
        rf_result        = rf_result,
        skor_akhir       = skor_akhir,
        skor_pakar       = skor_pakar,
        detail_mm        = detail_mm,
        detail_owa       = detail_owa,
        Q_func           = Q_func,
        bobot_kr         = bobot_kr,
        chart_kmkk       = chart_kmkk,
        makna_ts         = makna_ts,
        bobot            = bobot,
        cr               = cr,
        chart_ahp        = chart_ahp,
        saw_ranked       = topsis_ranked[:10], # Kompatibel dengan template (tampil 10 besar)
        top5             = top5,
        user_saw_rank    = user_saw_rank,
        user_combo       = user_combo,
        user_top5_item   = user_top5_item,
        menu_tidak_sehat = menu_tidak_sehat,
        pipeline_summary = pipeline_summary,
        ahp_detail       = ahp_result,
        tie_resolved     = kmkk_result.get('tie_resolved', False),
        tied_classes     = kmkk_result.get('tied_classes', []),
        macro_targets    = macro_targets,
        pct_cal          = pct_cal,
        pct_prot         = pct_prot,
        pct_fat          = pct_fat,
        pct_carb         = pct_carb,
        status_cal       = status_cal,
        status_prot      = status_prot,
        status_carb      = status_carb,
        status_fat       = status_fat,
        status_fiber     = status_fiber,
        status_vit       = status_vit,
        penyakit         = penyakit,
        preferensi       = preferensi,
        is_pantangan     = is_pantangan,
        is_vegetarian_conflict = is_vegetarian_conflict,
        pantangan_items  = pantangan_items,
        veg_conflict_items = veg_conflict_items,
        alasan_pantangan = alasan_pantangan,
        bmi              = bmi,
        bmi_status       = bmi_status,
        bmi_color        = bmi_color,
        components       = components,
        actual_nutrisi   = actual_nutrisi,
        hasil_deteksi_makanan = hasil_deteksi_makanan,
    )


# ============================================================
# Fix #4 — ADMIN PANEL (CRUD menu)
# ============================================================

MENU_MODELS = {
    'nasi':    MenuNasi,
    'lauk':    MenuLauk,
    'sayur':   MenuSayur,
    'buah':    MenuBuah,
    'minuman': MenuMinuman,
}
MENU_FIELDS = ['nama','kalori','protein','lemak','karbohidrat','serat','vitamin','vegetarian','tag_penyakit']

@app.route('/admin/analytics')
@admin_required
def admin_analytics():
    from models.analytics_service import (
        get_dataset_summary,
        get_nutritional_distribution,
        get_tkpi_statistics,
        get_image_dataset_stats,
        get_raw_data_previews
    )
    summary = get_dataset_summary()
    nutrition_dist = get_nutritional_distribution()
    tkpi_stats = get_tkpi_statistics()
    image_stats = get_image_dataset_stats()
    previews = get_raw_data_previews(limit=100)
    
    return render_template(
        'admin_analytics.html',
        summary=summary,
        nutrition_dist=nutrition_dist,
        tkpi_stats=tkpi_stats,
        image_stats=image_stats,
        previews=previews
    )

@app.route('/admin/analytics/import/<file_type>', methods=['POST'])
@admin_required
def admin_import_csv(file_type):
    if 'file_csv' not in request.files:
        flash('Tidak ada berkas yang diunggah.', 'danger')
        return redirect(url_for('admin_analytics'))
        
    file = request.files['file_csv']
    if file.filename == '':
        flash('Nama berkas kosong.', 'danger')
        return redirect(url_for('admin_analytics'))
        
    if file and file.filename.endswith('.csv'):
        # Validate columns
        import pandas as pd
        try:
            df = pd.read_csv(file)
            required_cols = {
                'nutrition': ['id', 'calories', 'proteins', 'fat', 'carbohydrate', 'name', 'image'],
                'tkpi': ['kode', 'nama_pangan', 'kelompok', 'kategori', 'tipe', 'asal', 'protein_g_per_100', 'water_content_percent', 'calories_per_100', 'satiety_score', 'keterangan']
            }
            
            target_cols = required_cols.get(file_type, [])
            missing_cols = [c for c in target_cols if c not in df.columns]
            
            if missing_cols:
                flash(f'Gagal mengunggah. Kolom berikut tidak ditemukan: {", ".join(missing_cols)}', 'danger')
                return redirect(url_for('admin_analytics'))
            
            # Save file
            target_path = os.path.join(app.root_path, 'datasets', 'nutrition.csv' if file_type == 'nutrition' else 'nutrisi_tkpi.csv')
            df.to_csv(target_path, index=False)
            flash(f'Dataset {file_type}.csv berhasil diperbarui!', 'success')
            
        except Exception as e:
            flash(f'Gagal memproses berkas CSV: {e}', 'danger')
    else:
        flash('Format berkas harus berupa CSV.', 'danger')
        
    return redirect(url_for('admin_analytics'))

def cari_gizi_aktual(nama_makanan, kategori):
    if not nama_makanan or len(nama_makanan.strip()) < 2:
        return None
    
    calories = None
    protein = None
    fat = None
    carbohydrate = None
    fiber = 0.0
    
    # 1. Cari di TKPI (Sumber Utama)
    try:
        tkpi_path = os.path.join(os.path.dirname(__file__), 'datasets', 'nutrisi_tkpi.csv')
        if os.path.exists(tkpi_path):
            df_tkpi = pd.read_csv(tkpi_path)
            df_tkpi['name_lower'] = df_tkpi['nama_pangan'].astype(str).str.lower().str.strip()
            search_term = nama_makanan.lower().strip()
            
            match_tkpi = df_tkpi[df_tkpi['name_lower'] == search_term]
            if match_tkpi.empty:
                match_tkpi = df_tkpi[df_tkpi['name_lower'].str.contains(search_term, na=False)]
            if match_tkpi.empty and ' ' in search_term:
                first_word = search_term.split(' ')[0]
                if len(first_word) > 2:
                    match_tkpi = df_tkpi[df_tkpi['name_lower'].str.contains(first_word, na=False)]
                    
            if not match_tkpi.empty:
                row = match_tkpi.iloc[0]
                calories = float(row.get('calories_per_100', 0))
                protein = float(row.get('protein_g_per_100', 0))
    except Exception as e:
        print(f"[SEARCH TKPI ERROR] {e}")
        
    # 2. Cari di nutrition.csv (Fallback / Pelengkap)
    try:
        nutrition_path = os.path.join(os.path.dirname(__file__), 'datasets', 'nutrition.csv')
        if os.path.exists(nutrition_path):
            df_nut = pd.read_csv(nutrition_path)
            df_nut['name_lower'] = df_nut['name'].astype(str).str.lower().str.strip()
            search_term = nama_makanan.lower().strip()
            
            match_nut = df_nut[df_nut['name_lower'] == search_term]
            if match_nut.empty:
                match_nut = df_nut[df_nut['name_lower'].str.contains(search_term, na=False)]
            if match_nut.empty and ' ' in search_term:
                first_word = search_term.split(' ')[0]
                if len(first_word) > 2:
                    match_nut = df_nut[df_nut['name_lower'].str.contains(first_word, na=False)]
                    
            if not match_nut.empty:
                row = match_nut.iloc[0]
                if calories is None:
                    calories = float(row.get('calories', 0))
                if protein is None:
                    protein = float(row.get('proteins', 0))
                fat = float(row.get('fat', 0))
                carbohydrate = float(row.get('carbohydrate', 0))
    except Exception as e:
        print(f"[SEARCH NUTRITION ERROR] {e}")
        
    if calories is None: calories = 0.0
    if protein is None: protein = 0.0
    if fat is None: fat = 0.0
    if carbohydrate is None: carbohydrate = 0.0
    
    if kategori == 'sayur':
        fiber = 2.0
    elif kategori == 'buah':
        fiber = 2.6
        
    return {
        'calories': calories,
        'proteins': protein,
        'fat': fat,
        'carbohydrate': carbohydrate,
        'fiber': fiber
    }


@app.route('/proses-foto-spk', methods=['POST'])
def process_photo_spk():
    if 'user_data' not in session:
        return redirect(url_for('form_user'))
        
    if 'gambar' not in request.files:
        flash('Tidak ada file gambar yang diunggah.', 'danger')
        return redirect(url_for('form_menu'))
        
    file = request.files['gambar']
    if file.filename == '':
        flash('Nama file gambar kosong.', 'danger')
        return redirect(url_for('form_menu'))
        
    if file:
        filename = file.filename
        import uuid
        unique_filename = f"{uuid.uuid4()}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(filepath)
        
        # Panggil Gemini API untuk deteksi makanan (Mengembalikan JSON)
        hasil = deteksi_makanan(filepath)
        
        import json
        try:
            detected_json = json.loads(hasil)
        except Exception as parse_err:
            print(f"[JSON PARSE ERROR] {parse_err}. Menggunakan fallback mock gizi.")
            # Fallback ke mock data jika Gemini gagal mengembalikan JSON valid
            from models.vision_service import deteksi_makanan as get_mock_food_json
            detected_json = json.loads(get_mock_food_json(filepath))
            
        # Proses gizi aktual untuk setiap komponen
        resolved_components = {}
        total_nutrisi = {
            'kalori': 0.0,
            'protein': 0.0,
            'lemak': 0.0,
            'karbohidrat': 0.0,
            'serat': 0.0
        }
        
        categories = ['karbohidrat', 'protein', 'sayur', 'buah', 'minuman']
        for cat in categories:
            comp = detected_json.get(cat, {})
            if not comp:
                comp = {"nama": "", "perkiraan_gram": 0, "perkiraan_ml": 0}
                
            nama = comp.get('nama', '').strip()
            # Gunakan perkiraan_gram atau perkiraan_ml tergantung jenis kategori
            gram = float(comp.get('perkiraan_gram', 0) if cat != 'minuman' else comp.get('perkiraan_ml', 0))
            
            if nama and gram > 0:
                gizi_base = cari_gizi_aktual(nama, cat)
                
                # Skala gizi per 100g ke gram/ml aktual
                scale_factor = gram / 100.0
                calories_scaled = round(gizi_base['calories'] * scale_factor, 1)
                proteins_scaled = round(gizi_base['proteins'] * scale_factor, 1)
                fat_scaled = round(gizi_base['fat'] * scale_factor, 1)
                carbs_scaled = round(gizi_base['carbohydrate'] * scale_factor, 1)
                fiber_scaled = round(gizi_base['fiber'] * scale_factor, 1)
                
                resolved_components[cat] = {
                    'nama': nama,
                    'porsi': gram,
                    'satuan': 'ml' if cat == 'minuman' else 'g',
                    'kalori': calories_scaled,
                    'protein': proteins_scaled,
                    'lemak': fat_scaled,
                    'karbohidrat': carbs_scaled,
                    'serat': fiber_scaled,
                    'confidence': comp.get('confidence', 90),
                    'box_2d': comp.get('box_2d', [0, 0, 0, 0])
                }
                
                total_nutrisi['kalori'] += calories_scaled
                total_nutrisi['protein'] += proteins_scaled
                total_nutrisi['lemak'] += fat_scaled
                total_nutrisi['karbohidrat'] += carbs_scaled
                total_nutrisi['serat'] += fiber_scaled
            else:
                resolved_components[cat] = {
                    'nama': '',
                    'porsi': 0,
                    'satuan': 'ml' if cat == 'minuman' else 'g',
                    'kalori': 0.0,
                    'protein': 0.0,
                    'lemak': 0.0,
                    'karbohidrat': 0.0,
                    'serat': 0.0,
                    'confidence': 0,
                    'box_2d': [0, 0, 0, 0]
                }
                
        # Bulatkan total nutrisi
        for key in total_nutrisi:
            total_nutrisi[key] = round(total_nutrisi[key], 1)
            
        # Draw bounding boxes
        annotated_filename = draw_bounding_boxes(filepath, resolved_components)
        if annotated_filename:
            session['foto_makanan_annotated'] = annotated_filename
        else:
            session['foto_makanan_annotated'] = None
            
        # Simpan ke session
        session['foto_makanan'] = unique_filename
        session['hasil_deteksi_makanan'] = ", ".join([v['nama'] for v in resolved_components.values() if v['nama']])
        session['detected_food_components'] = resolved_components
        session['detected_food_total_nutrisi'] = total_nutrisi
        
        # Simpan juga ke user_data agar tersinkronisasi
        session['user_data']['foto_makanan'] = unique_filename
        session['user_data']['hasil_deteksi_makanan'] = session['hasil_deteksi_makanan']
        session.modified = True
        
        return redirect(url_for('hasil_foto'))
        
    return redirect(url_for('form_menu'))


@app.route('/hasil-foto')
def hasil_foto():
    if 'user_data' not in session or 'detected_food_components' not in session:
        return redirect(url_for('form_user'))
        
    user_data = session['user_data']
    foto_makanan = session.get('foto_makanan')
    foto_makanan_annotated = session.get('foto_makanan_annotated')
    hasil_deteksi_makanan = session.get('hasil_deteksi_makanan')
    components = session.get('detected_food_components')
    actual_nutrisi = session.get('detected_food_total_nutrisi')
    
    penyakit = user_data.get('kondisi_penyakit', 'tidak_ada')
    preferensi = user_data.get('preferensi_makanan', 'semua')
    
    # 1. Hitung BMI
    berat = float(user_data.get('berat_badan', 60.0))
    tinggi = float(user_data.get('tinggi_badan', 165.0))
    tb_m = tinggi / 100.0
    bmi = round(berat / (tb_m ** 2), 1)
    if bmi < 18.5:
        bmi_status = "Kurus (Underweight)"
        bmi_color = "warning"
    elif 18.5 <= bmi < 25.0:
        bmi_status = "Normal"
        bmi_color = "success"
    elif 25.0 <= bmi < 30.0:
        bmi_status = "Gemuk (Overweight)"
        bmi_color = "warning"
    else:
        bmi_status = "Obesitas (Obese)"
        bmi_color = "danger"
        
    # 2. Random Forest (Kebutuhan Kalori & Gizi Kategori)
    jenis_kelamin = user_data.get('jenis_kelamin', 'L')
    try:
        from models.random_forest_model import predict_nutrition_needs
        rf_result = predict_nutrition_needs(
            umur=int(user_data['umur']),
            berat=berat,
            tinggi=tinggi,
            jenis_kelamin=jenis_kelamin,
            aktivitas=user_data['aktivitas_harian'],
            target=user_data['target_kesehatan']
        )
        kelas_rf = rf_result['kategori_gizi']
        kalori_rf = rf_result['kalori_sarapan_kkal']
    except Exception as e:
        print(f"[RF PREDICT ERROR] {e}")
        kelas_rf = "Seimbang"
        kalori_rf = 500.0
        rf_result = None
        
    # Hitung target gizi dinamis berdasarkan kelas_rf & kalori_rf
    def get_macro_targets(kalori, kelas):
        if kelas == 'Diet Sehat':
            p_pct, f_pct, c_pct = 0.25, 0.20, 0.55
        elif kelas == 'Energi Tinggi':
            p_pct, f_pct, c_pct = 0.15, 0.30, 0.55
        else: # Seimbang
            p_pct, f_pct, c_pct = 0.20, 0.25, 0.55
            
        return {
            'protein': round((kalori * p_pct) / 4.0, 1),
            'fat': round((kalori * f_pct) / 9.0, 1),
            'carbohydrate': round((kalori * c_pct) / 4.0, 1),
            'calories': round(kalori, 1)
        }
        
    macro_targets = get_macro_targets(kalori_rf, kelas_rf)
    
    # Hitung persentase kecukupan gizi aktual terhadap target
    pct_cal = round((actual_nutrisi['kalori'] / macro_targets['calories'] * 100), 1) if macro_targets['calories'] > 0 else 0
    pct_prot = round((actual_nutrisi['protein'] / macro_targets['protein'] * 100), 1) if macro_targets['protein'] > 0 else 0
    pct_fat = round((actual_nutrisi['lemak'] / macro_targets['fat'] * 100), 1) if macro_targets['fat'] > 0 else 0
    pct_carb = round((actual_nutrisi['karbohidrat'] / macro_targets['carbohydrate'] * 100), 1) if macro_targets['carbohydrate'] > 0 else 0
    
    # Hitung status indikator warna (Protein -> Hijau, Karbohidrat -> Kuning, Lemak -> Hijau/Kuning/Merah, Serat -> Biru, Vitamin -> Ungu)
    # 1. Kalori
    if pct_cal < 80:
        status_cal = {'label': 'Kurang', 'color': 'info', 'badge': '🟦'}
    elif pct_cal <= 120:
        status_cal = {'label': 'Sesuai', 'color': 'success', 'badge': '🟩'}
    else:
        status_cal = {'label': 'Berlebih', 'color': 'danger', 'badge': '🟥'}
        
    # 2. Protein
    if pct_prot < 80:
        status_prot = {'label': 'Kurang', 'color': 'warning', 'badge': '🟨'}
    else:
        status_prot = {'label': 'Cukup', 'color': 'success', 'badge': '🟩'}
        
    # 3. Karbohidrat
    if pct_carb < 80:
        status_carb = {'label': 'Kurang', 'color': 'info', 'badge': '🟦'}
    elif pct_carb <= 120:
        status_carb = {'label': 'Sesuai', 'color': 'warning', 'badge': '🟨'}
    else:
        status_carb = {'label': 'Berlebih', 'color': 'danger', 'badge': '🟥'}
        
    # 4. Lemak (Sesuai feedback user: <=100% Hijau, 100%-120% Kuning, >120% Merah)
    if pct_fat <= 100:
        status_fat = {'label': 'Sesuai', 'color': 'success', 'badge': '🟩'}
    elif pct_fat <= 120:
        status_fat = {'label': 'Mendekati Batas', 'color': 'warning', 'badge': '🟨'}
    else:
        status_fat = {'label': 'Berlebih', 'color': 'danger', 'badge': '🟥'}
        
    # 5. Serat
    if actual_nutrisi['serat'] >= 3.0:
        status_fiber = {'label': 'Cukup', 'color': 'info', 'badge': '🟦'}
    else:
        status_fiber = {'label': 'Kurang', 'color': 'warning', 'badge': '🟨'}

    # 6. Vitamin (Purple badge if fruit exists)
    has_fruit = bool(components.get('buah', {}).get('nama'))
    status_vit = {'label': 'Tinggi' if has_fruit else 'Kurang', 'color': 'secondary' if has_fruit else 'light', 'badge': '🟪' if has_fruit else '⬜'}
        
    # 3. AHP-TOPSIS Alternatif Rekomendasi
    ahp_result = compute_ahp(kelas_rf)
    bobot = ahp_result['bobot']
    
    all_nasi    = [row_to_dict(r) for r in MenuNasi.query.all()]
    all_lauk    = [row_to_dict(r) for r in MenuLauk.query.all()]
    all_sayur   = [row_to_dict(r) for r in MenuSayur.query.all()]
    all_buah    = [row_to_dict(r) for r in MenuBuah.query.all()]
    all_minuman = [row_to_dict(r) for r in MenuMinuman.query.all()]
    
    def filt(lst):
        from models.kmkk_model import get_pantangan_penyakit
        p_nama = get_pantangan_penyakit(penyakit).get('pantangan_menu', [])
        active_penyakit_list = [p.strip() for p in penyakit.split(',') if p.strip()]
        return [i for i in lst if
                (preferensi != 'vegetarian' or i.get('vegetarian', 1) == 1) and
                (penyakit == 'tidak_ada' or not any(p in [t.strip() for t in i.get('tag_penyakit', '').split(',')] for p in active_penyakit_list)) and
                i.get('nama') not in p_nama]
                
    # Ambil top N terbaik dari masing-masing kategori berdasarkan bobot AHP agar kombinasi tidak meledak
    top_nasi = get_top_individual_items(filt(all_nasi), bobot, top_n=5)
    top_lauk = get_top_individual_items(filt(all_lauk), bobot, top_n=4)
    top_sayur = get_top_individual_items(filt(all_sayur), bobot, top_n=5)
    top_buah = get_top_individual_items(filt(all_buah), bobot, top_n=5)
    top_minuman = get_top_individual_items(filt(all_minuman), bobot, top_n=4)

    combos = build_combinations(
        top_nasi, top_lauk, top_sayur,
        top_buah, top_minuman
    )
    
    from models.topsis_model import rank_menus_topsis
    topsis_ranked = rank_menus_topsis(combos, bobot)
    
    from models.decision_bayes import evaluate as bayes_evaluate
    top5 = bayes_evaluate(topsis_ranked, kelas_rf, top_n=5)
    
    # 4. Cek pantangan penyakit & vegetarian terhadap makanan terdeteksi
    from models.kmkk_model import get_pantangan_penyakit
    pantangan_info = get_pantangan_penyakit(penyakit)
    pantangan_menu = pantangan_info.get('pantangan_menu', [])
    alasan_pantangan = pantangan_info.get('alasan', '')
    
    is_pantangan = False
    pantangan_items = []
    for cat, comp in components.items():
        c_name = comp.get('nama', '')
        if not c_name:
            continue
        for p in pantangan_menu:
            if p.lower() in c_name.lower():
                is_pantangan = True
                pantangan_items.append(f"{c_name} ({cat})")
                break
            
    is_vegetarian_conflict = False
    veg_conflict_items = []
    non_veg_keywords = ['ayam', 'daging', 'sapi', 'babi', 'ikan', 'bebek', 'telur', 'bakso', 'rendang', 'sate', 'rawon', 'pempek']
    if preferensi == 'vegetarian':
        for cat, comp in components.items():
            c_name = comp.get('nama', '')
            if not c_name:
                continue
            for kw in non_veg_keywords:
                if kw in c_name.lower():
                    is_vegetarian_conflict = True
                    veg_conflict_items.append(f"{c_name} ({cat})")
                    break
                
    # 5. Simpan ke database
    try:
        new_user = User(
            nama               = user_data['nama'],
            umur               = int(user_data['umur']),
            berat_badan        = berat,
            tinggi_badan       = tinggi,
            jenis_kelamin      = jenis_kelamin,
            aktivitas_harian   = user_data['aktivitas_harian'],
            target_kesehatan   = user_data['target_kesehatan'],
            kondisi_tubuh      = user_data['kondisi_tubuh'],
            kondisi_penyakit   = penyakit,
            waktu_aktivitas    = user_data['waktu_aktivitas'],
            preferensi_makanan = user_data['preferensi_makanan'],
            foto_makanan       = foto_makanan,
            hasil_deteksi_makanan = hasil_deteksi_makanan
        )
        db.session.add(new_user)
        db.session.commit()
        user_id = new_user.id
        
        h = HistoriKeputusan(
            user_id             = user_id,
            nama_user           = user_data.get('nama'),
            umur                = user_data.get('umur'),
            berat_badan         = berat,
            tinggi_badan        = tinggi,
            jenis_kelamin       = jenis_kelamin,
            aktivitas           = user_data.get('aktivitas_harian'),
            target              = user_data.get('target_kesehatan'),
            kondisi_tubuh       = user_data.get('kondisi_tubuh'),
            kondisi_penyakit    = penyakit,
            waktu               = user_data.get('waktu_aktivitas'),
            preferensi          = user_data.get('preferensi_makanan'),
            kelas_kmkk          = kelas_rf,
            rekomendasi_terbaik = top5[0]['label'] if top5 else None,
            skor_rekomendasi    = top5[0]['skor_final'] if top5 else None,
            foto_makanan        = foto_makanan,
            hasil_deteksi_makanan = hasil_deteksi_makanan,
            nasi_pilihan        = components.get('karbohidrat', {}).get('nama', '-'),
            lauk_pilihan        = components.get('protein', {}).get('nama', '-'),
            sayur_pilihan       = components.get('sayur', {}).get('nama', '-'),
            buah_pilihan        = components.get('buah', {}).get('nama', '-'),
            minuman_pilihan     = components.get('minuman', {}).get('nama', '-')
        )
        db.session.add(h)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print(f"[DB SAVE ERROR FOTO] {e}")
        
    return render_template(
        'hasil_foto.html',
        user_data=user_data,
        foto_makanan=foto_makanan,
        foto_makanan_annotated=foto_makanan_annotated,
        hasil_deteksi_makanan=hasil_deteksi_makanan,
        components=components,
        actual_nutrisi=actual_nutrisi,
        bmi=bmi,
        bmi_status=bmi_status,
        bmi_color=bmi_color,
        rf_result=rf_result,
        kelas_rf=kelas_rf,
        kalori_rf=kalori_rf,
        is_pantangan=is_pantangan,
        is_vegetarian_conflict=is_vegetarian_conflict,
        pantangan_items=pantangan_items,
        veg_conflict_items=veg_conflict_items,
        alasan_pantangan=alasan_pantangan,
        top5=top5,
        penyakit=penyakit,
        preferensi=preferensi,
        macro_targets=macro_targets,
        pct_cal=pct_cal,
        pct_prot=pct_prot,
        pct_fat=pct_fat,
        pct_carb=pct_carb,
        status_cal=status_cal,
        status_prot=status_prot,
        status_carb=status_carb,
        status_fat=status_fat,
        status_fiber=status_fiber,
        status_vit=status_vit
    )

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if session.get('admin_logged_in'):
        return redirect(url_for('admin'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        admin_user = app.config.get('ADMIN_USERNAME', 'admin')
        admin_pass = app.config.get('ADMIN_PASSWORD', 'spkSarapansehat')
        if username == admin_user and password == admin_pass:
            session['admin_logged_in'] = True
            session.modified = True
            flash('Berhasil masuk ke panel admin.', 'success')
            return redirect(url_for('admin'))
        else:
            flash('Username atau password admin salah!', 'danger')
            
    return render_template('admin_login.html')

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    flash('Berhasil keluar dari panel admin.', 'success')
    return redirect(url_for('dashboard'))

@app.route('/admin')
@admin_required
def admin():
    stats   = {k: m.query.count() for k, m in MENU_MODELS.items()}
    histori = HistoriKeputusan.query.order_by(
                  HistoriKeputusan.created_at.desc()).limit(20).all()
    return render_template('admin.html', stats=stats, histori=histori)

@app.route('/admin/menu/<kategori>')
@admin_required
def admin_menu(kategori):
    if kategori not in MENU_MODELS:
        return redirect(url_for('admin'))
    items = MENU_MODELS[kategori].query.all()
    return render_template('admin_menu.html', kategori=kategori,
                           items=items, fields=MENU_FIELDS)

@app.route('/admin/menu/<kategori>/add', methods=['GET','POST'])
@admin_required
def admin_add_menu(kategori):
    if kategori not in MENU_MODELS:
        return redirect(url_for('admin'))
    if request.method == 'POST':
        Model = MENU_MODELS[kategori]
        item  = Model(
            nama         = request.form.get('nama'),
            kalori       = float(request.form.get('kalori', 0)),
            protein      = float(request.form.get('protein', 0)),
            lemak        = float(request.form.get('lemak', 0)),
            karbohidrat  = float(request.form.get('karbohidrat', 0)),
            serat        = float(request.form.get('serat', 0)),
            vitamin      = float(request.form.get('vitamin', 0)),
            vegetarian   = 1 if request.form.get('vegetarian') else 0,
            tag_penyakit = request.form.get('tag_penyakit', ''),
        )
        db.session.add(item)
        db.session.commit()
        flash(f'Menu {item.nama} berhasil ditambahkan!', 'success')
        return redirect(url_for('admin_menu', kategori=kategori))
    return render_template('admin_form_menu.html', kategori=kategori,
                           item=None, action='Tambah')

@app.route('/admin/menu/<kategori>/edit/<int:item_id>', methods=['GET','POST'])
@admin_required
def admin_edit_menu(kategori, item_id):
    if kategori not in MENU_MODELS:
        return redirect(url_for('admin'))
    Model = MENU_MODELS[kategori]
    item  = Model.query.get_or_404(item_id)
    if request.method == 'POST':
        item.nama         = request.form.get('nama')
        item.kalori       = float(request.form.get('kalori', 0))
        item.protein      = float(request.form.get('protein', 0))
        item.lemak        = float(request.form.get('lemak', 0))
        item.karbohidrat  = float(request.form.get('karbohidrat', 0))
        item.serat        = float(request.form.get('serat', 0))
        item.vitamin      = float(request.form.get('vitamin', 0))
        item.vegetarian   = 1 if request.form.get('vegetarian') else 0
        item.tag_penyakit = request.form.get('tag_penyakit', '')
        db.session.commit()
        flash(f'Menu {item.nama} berhasil diperbarui!', 'success')
        return redirect(url_for('admin_menu', kategori=kategori))
    return render_template('admin_form_menu.html', kategori=kategori,
                           item=item, action='Edit')

@app.route('/admin/menu/<kategori>/delete/<int:item_id>', methods=['POST'])
@admin_required
def admin_delete_menu(kategori, item_id):
    if kategori not in MENU_MODELS:
        return redirect(url_for('admin'))
    item = MENU_MODELS[kategori].query.get_or_404(item_id)
    nama = item.nama
    db.session.delete(item)
    db.session.commit()
    flash(f'Menu {nama} berhasil dihapus.', 'warning')
    return redirect(url_for('admin_menu', kategori=kategori))

@app.route('/histori')
def histori():
    records = HistoriKeputusan.query.order_by(
                  HistoriKeputusan.created_at.desc()).limit(50).all()
    return render_template('histori.html', records=records)

@app.route('/reset')
def reset():
    session.clear()
    return redirect(url_for('dashboard'))


if __name__ == '__main__':
    with app.app_context():
        try:
            db.session.execute(db.text("ALTER TABLE users MODIFY COLUMN kondisi_penyakit VARCHAR(255) DEFAULT 'tidak_ada'"))
            db.session.commit()
            print("[MIGRATION] Altered users.kondisi_penyakit to VARCHAR(255) successfully.")
        except Exception as e:
            db.session.rollback()
            print(f"[MIGRATION WARNING] Could not alter users.kondisi_penyakit: {e}")
    app.run(debug=True, host='0.0.0.0', port=5000)