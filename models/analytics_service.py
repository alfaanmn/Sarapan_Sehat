import os
import pandas as pd

# Absolute paths based on workspace structure
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASETS_DIR = os.path.join(BASE_DIR, 'datasets')
NUTRITION_PATH = os.path.join(DATASETS_DIR, 'nutrition.csv')
TKPI_PATH = os.path.join(DATASETS_DIR, 'nutrisi_tkpi.csv')
IMAGES_DIR = os.path.join(DATASETS_DIR, 'indonesian_food_images')

def get_dataset_summary():
    """
    Mengembalikan ringkasan jumlah data di CSV dan jumlah total file gambar.
    """
    summary = {
        'nutrition_rows': 0,
        'tkpi_rows': 0,
        'total_images': 0,
        'categories_count': 0
    }
    
    # 1. Total rows in nutrition.csv
    if os.path.exists(NUTRITION_PATH):
        try:
            df = pd.read_csv(NUTRITION_PATH)
            summary['nutrition_rows'] = len(df)
        except Exception as e:
            print(f"[ANALYTICS ERROR] Gagal membaca nutrition.csv: {e}")
            
    # 2. Total rows in nutrisi_tkpi.csv
    if os.path.exists(TKPI_PATH):
        try:
            df = pd.read_csv(TKPI_PATH)
            summary['tkpi_rows'] = len(df)
        except Exception as e:
            print(f"[ANALYTICS ERROR] Gagal membaca nutrisi_tkpi.csv: {e}")
            
    # 3. Total images in indonesian_food_images
    original_images_dir = os.path.join(IMAGES_DIR, 'Original')
    if os.path.exists(original_images_dir):
        image_extensions = ('.jpg', '.jpeg', '.png', '.webp', '.bmp')
        total_files = 0
        categories = 0
        for root, dirs, files in os.walk(original_images_dir):
            # Hanya hitung kategori level pertama di bawah 'Original'
            if root == original_images_dir:
                categories = len(dirs)
            for f in files:
                if f.lower().endswith(image_extensions):
                    total_files += 1
        summary['total_images'] = total_files
        summary['categories_count'] = categories
        
    return summary

def get_nutritional_distribution():
    """
    Mengambil rata-rata nutrisi dari nutrition.csv untuk visualisasi Radar/Bar.
    """
    dist = {
        'avg_calories': 0.0,
        'avg_proteins': 0.0,
        'avg_fat': 0.0,
        'avg_carbohydrate': 0.0,
        'max_calories': 0.0,
        'max_proteins': 0.0,
        'max_fat': 0.0,
        'max_carbohydrate': 0.0,
        'total_records': 0
    }
    
    if os.path.exists(NUTRITION_PATH):
        try:
            df = pd.read_csv(NUTRITION_PATH)
            dist['total_records'] = len(df)
            dist['avg_calories'] = round(float(df['calories'].mean()), 2)
            dist['avg_proteins'] = round(float(df['proteins'].mean()), 2)
            dist['avg_fat'] = round(float(df['fat'].mean()), 2)
            dist['avg_carbohydrate'] = round(float(df['carbohydrate'].mean()), 2)
            
            dist['max_calories'] = round(float(df['calories'].max()), 2)
            dist['max_proteins'] = round(float(df['proteins'].max()), 2)
            dist['max_fat'] = round(float(df['fat'].max()), 2)
            dist['max_carbohydrate'] = round(float(df['carbohydrate'].max()), 2)
        except Exception as e:
            print(f"[ANALYTICS ERROR] Gagal memproses gizi di nutrition.csv: {e}")
            
    return dist

def get_tkpi_statistics():
    """
    Menganalisis sebaran kelompok dan gizi di nutrisi_tkpi.csv.
    """
    stats = {
        'groups': {},
        'avg_calories': 0.0,
        'avg_protein': 0.0,
        'avg_satiety': 0.0,
        'avg_water': 0.0,
    }
    
    if os.path.exists(TKPI_PATH):
        try:
            df = pd.read_csv(TKPI_PATH)
            
            # Sebaran kelompok pangan (e.g. Serealia, Sayuran, Daging)
            group_counts = df['kelompok'].value_counts().to_dict()
            stats['groups'] = {str(k): int(v) for k, v in group_counts.items()}
            
            # Rata-rata gizi per 100g
            stats['avg_calories'] = round(float(df['calories_per_100'].mean()), 2)
            stats['avg_protein'] = round(float(df['protein_g_per_100'].mean()), 2)
            
            # Cek jika kolom satiety_score dan water_content_percent ada
            if 'satiety_score' in df.columns:
                stats['avg_satiety'] = round(float(df['satiety_score'].dropna().mean()), 2)
            if 'water_content_percent' in df.columns:
                stats['avg_water'] = round(float(df['water_content_percent'].dropna().mean()), 2)
                
        except Exception as e:
            print(f"[ANALYTICS ERROR] Gagal memproses data TKPI: {e}")
            
    return stats

def get_image_dataset_stats():
    """
    Menghitung sebaran jumlah file gambar per kategori di datasets/indonesian_food_images/Original.
    """
    stats = {}
    original_images_dir = os.path.join(IMAGES_DIR, 'Original')
    if os.path.exists(original_images_dir):
        image_extensions = ('.jpg', '.jpeg', '.png', '.webp', '.bmp')
        try:
            for item in os.listdir(original_images_dir):
                item_path = os.path.join(original_images_dir, item)
                if os.path.isdir(item_path):
                    # Hitung file di dalam subfolder ini
                    count = 0
                    for f in os.listdir(item_path):
                        if f.lower().endswith(image_extensions):
                            count += 1
                    # Format nama kategori biar bagus (misal: bebek_betutu -> Bebek Betutu)
                    formatted_name = item.replace('_', ' ').title()
                    stats[formatted_name] = count
        except Exception as e:
            print(f"[ANALYTICS ERROR] Gagal memindai folder citra: {e}")
            
    # Urutkan berdasarkan jumlah terbanyak
    return dict(sorted(stats.items(), key=lambda x: x[1], reverse=True))

def get_raw_data_previews(limit=100):
    """
    Mengambil data mentah untuk dieksplorasi di tabel.
    """
    previews = {
        'nutrition': [],
        'tkpi': []
    }
    
    if os.path.exists(NUTRITION_PATH):
        try:
            df = pd.read_csv(NUTRITION_PATH)
            # Konversi float ke regular python float untuk kompatibilitas JSON
            previews['nutrition'] = df.head(limit).fillna('').to_dict(orient='records')
        except Exception as e:
            print(f"[ANALYTICS ERROR] Gagal mengambil data pratinjau nutrition: {e}")
            
    if os.path.exists(TKPI_PATH):
        try:
            df = pd.read_csv(TKPI_PATH)
            previews['tkpi'] = df.head(limit).fillna('').to_dict(orient='records')
        except Exception as e:
            print(f"[ANALYTICS ERROR] Gagal mengambil data pratinjau TKPI: {e}")
            
    return previews
