import numpy as np

CRITERIA = ['kalori', 'protein', 'lemak', 'karbohidrat', 'serat', 'vitamin']

BENEFIT = {
    'kalori':       True,
    'protein':      True,
    'lemak':        False, # Cost
    'karbohidrat':  True,
    'serat':        True,
    'vitamin':      True,
}

def rank_menus_topsis(menu_combinations: list, bobot: dict) -> list:
    """
    Meranking kombinasi menu sarapan menggunakan metode TOPSIS.
    Input : daftar kombinasi menu (list of dict) + bobot kriteria AHP (dict)
    Output: list of dict kombinasi menu terurut lengkap dengan skor TOPSIS, d+, dan d-
    """
    if not menu_combinations:
        return []

    m = len(menu_combinations)
    n = len(CRITERIA)
    
    # 1. Buat matriks keputusan X (m x n)
    X = np.zeros((m, n), dtype=float)
    for i, combo in enumerate(menu_combinations):
        for j, crit in enumerate(CRITERIA):
            X[i, j] = combo.get(crit, 0.0)

    # 2. Normalisasi matriks keputusan (R)
    # R_ij = X_ij / sqrt(sum_i(X_ij^2))
    norm_pembagi = np.sqrt(np.sum(X**2, axis=0))
    R = np.zeros_like(X, dtype=float)
    for j in range(n):
        if norm_pembagi[j] != 0:
            R[:, j] = X[:, j] / norm_pembagi[j]
        else:
            R[:, j] = 0.0

    # 3. Matriks ternormalisasi terbobot (V)
    # V_ij = R_ij * w_j
    w = np.array([bobot.get(c, 1.0/n) for c in CRITERIA], dtype=float)
    # Normalisasi bobot agar totalnya 1
    if w.sum() != 0:
        w = w / w.sum()
        
    V = R * w

    # 4. Tentukan Solusi Ideal Positif (A+) dan Solusi Ideal Negatif (A-)
    A_pos = np.zeros(n)
    A_neg = np.zeros(n)
    
    for j, crit in enumerate(CRITERIA):
        col = V[:, j]
        if BENEFIT[crit]:
            A_pos[j] = col.max()
            A_neg[j] = col.min()
        else: # Cost
            A_pos[j] = col.min()
            A_neg[j] = col.max()

    # 5. Hitung jarak ke Solusi Ideal Positif (D_i+) dan Jarak Solusi Ideal Negatif (D_i-)
    D_pos = np.sqrt(np.sum((V - A_pos)**2, axis=1))
    D_neg = np.sqrt(np.sum((V - A_neg)**2, axis=1))

    # 6. Hitung Nilai Preferensi / Kedekatan (C_i)
    # C_i = D_neg_i / (D_pos_i + D_neg_i)
    C = np.zeros(m)
    for i in range(m):
        penyebut = D_pos[i] + D_neg[i]
        if penyebut != 0:
            C[i] = D_neg[i] / penyebut
        else:
            C[i] = 0.0

    # 7. Susun hasil
    results = []
    for i, combo in enumerate(menu_combinations):
        results.append({
            'label':          combo['label'],
            'skor_topsis':    round(float(C[i]), 4),
            'skor_saw':       round(float(C[i]), 4), # Kompatibilitas dengan backend lama
            'd_pos':          round(float(D_pos[i]), 4),
            'd_neg':          round(float(D_neg[i]), 4),
            'nutrisi':        {c: combo.get(c, 0) for c in CRITERIA},
            'nasi':           combo.get('nasi',    '-'),
            'lauk':           combo.get('lauk',    '-'),
            'sayur':          combo.get('sayur',   '-'),
            'buah':           combo.get('buah',    '-'),
            'minuman':        combo.get('minuman', '-'),
        })

    # Urutkan berdasarkan skor TOPSIS tertinggi ke terendah
    results.sort(key=lambda x: x['skor_topsis'], reverse=True)
    
    # Tambahkan ranking
    for rank, item in enumerate(results, start=1):
        item['ranking'] = rank

    return results
