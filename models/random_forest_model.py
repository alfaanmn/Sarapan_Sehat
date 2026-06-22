import os
import pickle
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.preprocessing import LabelEncoder

# Paths for saved models
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_CLASS_PATH = os.path.join(BASE_DIR, 'rf_classifier.pkl')
MODEL_REG_PATH = os.path.join(BASE_DIR, 'rf_regressor.pkl')

def hitung_tdee_medis(umur, berat, tinggi, jenis_kelamin, aktivitas):
    """
    Menghitung TDEE medis menggunakan rumus Harris-Benedict.
    """
    if jenis_kelamin.upper() == 'L':
        bmr = 88.362 + (13.397 * berat) + (4.799 * tinggi) - (5.677 * umur)
    else:
        bmr = 447.593 + (9.247 * berat) + (3.098 * tinggi) - (4.330 * umur)
        
    faktor_aktivitas = {
        'ringan': 1.375,
        'sedang': 1.55,
        'berat': 1.725
    }
    
    act_val = faktor_aktivitas.get(str(aktivitas).lower(), 1.2)
    return bmr * act_val

def generate_synthetic_data(num_samples=2500):
    """
    Membuat dataset kesehatan sintetis berdasarkan formulasi medis
    untuk melatih model Random Forest.
    """
    np.random.seed(42)
    
    # Generate fitur
    umur = np.random.randint(15, 75, num_samples)
    berat = np.random.uniform(40, 110, num_samples)
    tinggi = np.random.uniform(145, 195, num_samples)
    jenis_kelamin = np.random.choice(['L', 'P'], num_samples)
    aktivitas = np.random.choice(['ringan', 'sedang', 'berat'], num_samples)
    target = np.random.choice(['diet', 'energi', 'seimbang'], num_samples)
    
    # Hitung TDEE dan sesuaikan dengan target
    kalori_harian = []
    kategori_gizi = []
    
    for i in range(num_samples):
        tdee = hitung_tdee_medis(umur[i], berat[i], tinggi[i], jenis_kelamin[i], aktivitas[i])
        
        # Penyesuaian Kalori Harian berdasarkan Target Kesehatan
        if target[i] == 'diet':
            kalori_target = tdee - 500  # Defisit kalori
            kat = 'Diet Sehat'
        elif target[i] == 'energi':
            kalori_target = tdee + 500  # Surplus kalori
            kat = 'Energi Tinggi'
        else:
            kalori_target = tdee        # Maintenance
            kat = 'Seimbang'
            
        # Kalori sarapan diasumsikan sekitar 25% - 30% dari total kalori harian
        kalori_sarapan = kalori_target * 0.28
        kalori_harian.append(round(kalori_sarapan, 1))
        kategori_gizi.append(kat)
        
    df = pd.DataFrame({
        'umur': umur,
        'berat_badan': berat,
        'tinggi_badan': tinggi,
        'jenis_kelamin': jenis_kelamin,
        'aktivitas_harian': aktivitas,
        'target_kesehatan': target,
        'kalori_sarapan': kalori_harian,
        'kategori_gizi': kategori_gizi
    })
    return df

def train_rf_models():
    """
    Melatih model Random Forest Classifier & Regressor lalu menyimpannya ke file .pkl
    """
    print("[RF TRAINING] Menyiapkan dataset latih...")
    df = generate_synthetic_data(num_samples=3000)
    
    # Encoding categorical features
    # Jenis kelamin: L=0, P=1
    df['jk_encoded'] = df['jenis_kelamin'].map({'L': 0, 'P': 1})
    # Aktivitas: ringan=0, sedang=1, berat=2
    df['act_encoded'] = df['aktivitas_harian'].map({'ringan': 0, 'sedang': 1, 'berat': 2})
    # Target: diet=0, energi=1, seimbang=2
    df['target_encoded'] = df['target_kesehatan'].map({'diet': 0, 'energi': 1, 'seimbang': 2})
    
    X = df[['umur', 'berat_badan', 'tinggi_badan', 'jk_encoded', 'act_encoded', 'target_encoded']]
    y_class = df['kategori_gizi']
    y_reg = df['kalori_sarapan']
    
    # 1. Train Classifier (Mengklasifikasi Kategori Gizi)
    clf = RandomForestClassifier(n_estimators=100, random_state=42)
    clf.fit(X, y_class)
    
    # 2. Train Regressor (Memprediksi Kebutuhan Kalori Sarapan)
    reg = RandomForestRegressor(n_estimators=100, random_state=42)
    reg.fit(X, y_reg)
    
    # Simpan model
    with open(MODEL_CLASS_PATH, 'wb') as f:
        pickle.dump(clf, f)
    with open(MODEL_REG_PATH, 'wb') as f:
        pickle.dump(reg, f)
        
    print("[RF TRAINING] Sukses melatih dan menyimpan model Random Forest!")

def predict_nutrition_needs(umur, berat, tinggi, jenis_kelamin, aktivitas, target):
    """
    Melakukan prediksi kategori gizi dan kebutuhan kalori sarapan.
    Melatih model jika file model .pkl tidak ditemukan.
    """
    if not os.path.exists(MODEL_CLASS_PATH) or not os.path.exists(MODEL_REG_PATH):
        train_rf_models()
        
    with open(MODEL_CLASS_PATH, 'rb') as f:
        clf = pickle.load(f)
    with open(MODEL_REG_PATH, 'rb') as f:
        reg = pickle.load(f)
        
    # Preprocessing input
    jk_val = 0 if str(jenis_kelamin).upper() == 'L' else 1
    
    act_map = {'ringan': 0, 'sedang': 1, 'berat': 2}
    act_val = act_map.get(str(aktivitas).lower(), 1)
    
    target_map = {'diet': 0, 'energi': 1, 'seimbang': 2}
    target_val = target_map.get(str(target).lower(), 2)
    
    # Buat feature vector dengan nama kolom sesuai dengan training
    cols = ['umur', 'berat_badan', 'tinggi_badan', 'jk_encoded', 'act_encoded', 'target_encoded']
    X_input = pd.DataFrame([[umur, berat, tinggi, jk_val, act_val, target_val]], columns=cols)
    
    # Prediksi
    pred_class = clf.predict(X_input)[0]
    pred_calories = reg.predict(X_input)[0]
    
    # Dapatkan probabilitas keyakinan model
    class_probs = clf.predict_proba(X_input)[0]
    classes = clf.classes_
    confidence = round(max(class_probs) * 100, 1)
    
    detail_probs = {classes[i]: round(class_probs[i] * 100, 1) for i in range(len(classes))}
    
    return {
        'kategori_gizi': pred_class,
        'kalori_sarapan_kkal': round(pred_calories, 1),
        'confidence_percentage': confidence,
        'probability_details': detail_probs
    }

if __name__ == '__main__':
    # Test training and prediction
    res = predict_nutrition_needs(20, 70, 175, 'L', 'sedang', 'diet')
    print("Hasil Prediksi Test:", res)
