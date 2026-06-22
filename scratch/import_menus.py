import os
import re
import sys
import pandas as pd

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, db, MenuNasi, MenuLauk, MenuSayur, MenuBuah, MenuMinuman

def clean_name(name):
    name = re.sub(r'\s+', ' ', name).strip()
    return name

def is_vegetarian(name, category):
    if category in ['sayur', 'buah']:
        return True
    
    non_veg_keywords = [
        'ayam', 'daging', 'sapi', 'kambing', 'babi', 'ikan', 'udang', 'cumi', 
        'bebek', 'angsa', 'babat', 'kornet', 'sosis', 'nugget', 'bakso', 'dendeng',
        'abon', 'huma', 'hewan', 'dideh', 'darah', 'kerbau', 'kuda', 'teriyaki', 'yakiniku'
    ]
    name_lower = name.lower()
    return not any(kw in name_lower for kw in non_veg_keywords)

def get_disease_tags(name, calories, protein, fat, carbs, fiber):
    tags = []
    name_lower = name.lower()
    
    # Diabetes
    if 'nasi putih' in name_lower or 'bubur' in name_lower or 'manis' in name_lower or 'sirup' in name_lower:
        tags.append('diabetes')
    elif carbs > 50 and fiber < 2:
        tags.append('diabetes')
        
    # Hipertensi
    if 'kopi' in name_lower or 'kafein' in name_lower or 'daging sapi' in name_lower:
        tags.append('hipertensi')
    elif fat > 20:
        tags.append('hipertensi')
        
    # Kolesterol
    if 'daging sapi' in name_lower or 'goreng' in name_lower or 'omelette' in name_lower:
        tags.append('kolesterol')
    elif fat > 15:
        tags.append('kolesterol')
        
    # Asam Urat
    if any(kw in name_lower for kw in ['daging', 'sapi', 'kambing', 'tuna', 'cumi', 'udang', 'seafood', 'babat', 'hati']):
        tags.append('asam_urat')
        
    # Maag
    if any(kw in name_lower for kw in ['kopi', 'teh', 'jeruk', 'lemon', 'cabai', 'pedas', 'asam']):
        tags.append('maag')
        
    # Anemia
    if 'teh' in name_lower or 'kopi' in name_lower:
        tags.append('anemia')
        
    return ','.join(tags)

def import_datasets():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    datasets_dir = os.path.join(base_dir, 'datasets')
    tkpi_path = os.path.join(datasets_dir, 'nutrisi_tkpi.csv')
    nutrition_path = os.path.join(datasets_dir, 'nutrition.csv')
    
    df_tkpi = pd.read_csv(tkpi_path) if os.path.exists(tkpi_path) else None
    df_nut = pd.read_csv(nutrition_path) if os.path.exists(nutrition_path) else None
    
    print(f"TKPI Rows: {len(df_tkpi) if df_tkpi is not None else 0}")
    print(f"Nutrition Rows: {len(df_nut) if df_nut is not None else 0}")
    
    merged_data = {}
    
    # 1. Import from nutrition.csv
    if df_nut is not None:
        for idx, row in df_nut.iterrows():
            name = clean_name(str(row['name']))
            if not name or len(name) < 2:
                continue
            
            category = 'lauk'
            name_lower = name.lower()
            
            if any(kw in name_lower for kw in ['nasi', 'beras', 'ketan', 'oatmeal', 'bubur', 'tiwul', 'singkong', 'kentang', 'talas', 'bihun', 'mie', 'roti', 'gandum', 'serealia', 'ubi', 'sagu']):
                category = 'nasi'
            elif any(kw in name_lower for kw in ['sayur', 'bayam', 'kangkung', 'sawi', 'buncis', 'wortel', 'brokoli', 'tomat', 'selada', 'kubis', 'terong', 'labu', 'sop', 'tumis', 'daun', 'kecipir', 'kemangi', 'rebung']):
                category = 'sayur'
            elif any(kw in name_lower for kw in ['pisang', 'apel', 'pepaya', 'jeruk', 'alpukat', 'nanas', 'mangga', 'semangka', 'melon', 'strawberry', 'anggur', 'buah', 'cempedak', 'durian', 'rambutan', 'jambu', 'salak']):
                category = 'buah'
            elif any(kw in name_lower for kw in ['air', 'susu', 'jus', 'teh', 'kopi', 'smoothie', 'sirup', 'minuman', 'wedang', 'bir', 'alkohol']):
                category = 'minuman'
                
            merged_data[name.lower()] = {
                'nama': name,
                'category': category,
                'kalori': float(row.get('calories', 0)),
                'protein': float(row.get('proteins', 0)),
                'lemak': float(row.get('fat', 0)),
                'karbohidrat': float(row.get('carbohydrate', 0)),
                'serat': 2.0 if category == 'sayur' else (2.6 if category == 'buah' else 0.5),
                'vitamin': 5.0 if category == 'buah' else (3.0 if category == 'sayur' else 0.0),
            }
            
    # 2. Merge with TKPI data
    if df_tkpi is not None:
        for idx, row in df_tkpi.iterrows():
            name = clean_name(str(row['nama_pangan']))
            if not name or len(name) < 2:
                continue
            
            kelompok = str(row['kelompok']).lower()
            category = 'lauk'
            
            if 'serealia' in kelompok or 'umbi berpati' in kelompok:
                category = 'nasi'
            elif 'sayur' in kelompok:
                category = 'sayur'
            elif 'buah' in kelompok:
                category = 'buah'
            elif 'susu' in kelompok or any(kw in name.lower() for kw in ['air', 'susu', 'jus', 'teh', 'kopi', 'smoothie', 'sirup', 'minuman', 'wedang']):
                category = 'minuman'
                
            key = name.lower()
            if key in merged_data:
                if pd.notna(row.get('calories_per_100')):
                    merged_data[key]['kalori'] = float(row['calories_per_100'])
                if pd.notna(row.get('protein_g_per_100')):
                    merged_data[key]['protein'] = float(row['protein_g_per_100'])
            else:
                merged_data[key] = {
                    'nama': name,
                    'category': category,
                    'kalori': float(row.get('calories_per_100', 0)) if pd.notna(row.get('calories_per_100')) else 0.0,
                    'protein': float(row.get('protein_g_per_100', 0)) if pd.notna(row.get('protein_g_per_100')) else 0.0,
                    'lemak': 0.0,
                    'karbohidrat': 0.0,
                    'serat': 2.0 if category == 'sayur' else (2.6 if category == 'buah' else 0.5),
                    'vitamin': 5.0 if category == 'buah' else (3.0 if category == 'sayur' else 0.0),
                }
                
    db_models = {
        'nasi': MenuNasi,
        'lauk': MenuLauk,
        'sayur': MenuSayur,
        'buah': MenuBuah,
        'minuman': MenuMinuman
    }
    
    inserted_counts = {k: 0 for k in db_models}
    skipped_counts = {k: 0 for k in db_models}
    
    with app.app_context():
        existing_names = {
            'nasi': {m.nama.lower().strip() for m in MenuNasi.query.all()},
            'lauk': {m.nama.lower().strip() for m in MenuLauk.query.all()},
            'sayur': {m.nama.lower().strip() for m in MenuSayur.query.all()},
            'buah': {m.nama.lower().strip() for m in MenuBuah.query.all()},
            'minuman': {m.nama.lower().strip() for m in MenuMinuman.query.all()}
        }
        
        for key, food in merged_data.items():
            cat = food['category']
            Model = db_models[cat]
            clean_food_name = food['nama'].strip()
            
            if clean_food_name.lower() in existing_names[cat]:
                skipped_counts[cat] += 1
                continue
                
            veg = 1 if is_vegetarian(clean_food_name, cat) else 0
            tag_peny = get_disease_tags(
                clean_food_name, food['kalori'], food['protein'], 
                food['lemak'], food['karbohidrat'], food['serat']
            )
            
            item = Model(
                nama=clean_food_name,
                kalori=food['kalori'],
                protein=food['protein'],
                lemak=food['lemak'],
                karbohidrat=food['karbohidrat'],
                serat=food['serat'],
                vitamin=food['vitamin'],
                vegetarian=veg,
                tag_penyakit=tag_peny
            )
            db.session.add(item)
            inserted_counts[cat] += 1
            
            if (inserted_counts[cat] % 100) == 0:
                db.session.commit()
                
        db.session.commit()
        
    print("\n--- IMPORT SUMMARY ---")
    for cat in db_models:
        print(f"Kategori {cat.upper()}: Dimasukkan = {inserted_counts[cat]}, Diskip = {skipped_counts[cat]}")

if __name__ == '__main__':
    import_datasets()
