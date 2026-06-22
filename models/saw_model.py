"""
SAW - Simple Additive Weighting
Tujuan: Meranking kombinasi menu sarapan berdasarkan bobot AHP
Input : bobot_ahp (dict) + daftar kombinasi menu (list of dict nutrisi)
Output: ranking kombinasi menu
"""

import numpy as np
from itertools import product as cart_product

CRITERIA = ['kalori', 'protein', 'lemak', 'karbohidrat', 'serat', 'vitamin']

BENEFIT = {
    'kalori':       True,
    'protein':      True,
    'lemak':        False,
    'karbohidrat':  True,
    'serat':        True,
    'vitamin':      True,
}


def _normalize(matrix: np.ndarray) -> np.ndarray:
    norm = np.zeros_like(matrix, dtype=float)
    for j, crit in enumerate(CRITERIA):
        col = matrix[:, j]
        if BENEFIT[crit]:
            max_val = col.max()
            norm[:, j] = col / max_val if max_val != 0 else col
        else:
            min_val = col.min()
            norm[:, j] = min_val / col if (col != 0).all() else (col == min_val).astype(float)
    return norm


def rank_menus(menu_combinations: list, bobot: dict) -> list:
    if not menu_combinations:
        return []

    m = len(menu_combinations)
    matrix = np.zeros((m, len(CRITERIA)), dtype=float)
    for i, combo in enumerate(menu_combinations):
        for j, crit in enumerate(CRITERIA):
            matrix[i, j] = combo.get(crit, 0.0)

    norm_matrix = _normalize(matrix)

    w = np.array([bobot.get(c, 1/len(CRITERIA)) for c in CRITERIA], dtype=float)
    w = w / w.sum()

    scores = norm_matrix @ w

    results = []
    for i, combo in enumerate(menu_combinations):
        results.append({
            'label':    combo['label'],
            'skor_saw': round(float(scores[i]), 4),
            'nutrisi':  {c: combo.get(c, 0) for c in CRITERIA},
            'nasi':     combo.get('nasi',    '-'),
            'lauk':     combo.get('lauk',    '-'),
            'sayur':    combo.get('sayur',   '-'),
            'buah':     combo.get('buah',    '-'),
            'minuman':  combo.get('minuman', '-'),
        })

    results.sort(key=lambda x: x['skor_saw'], reverse=True)
    for rank, item in enumerate(results, start=1):
        item['ranking'] = rank

    return results


def build_combinations(nasi_list, lauk_list, sayur_list, buah_list, minuman_list) -> list:
    combos = []
    for n, l, s, b, m in cart_product(nasi_list, lauk_list, sayur_list, buah_list, minuman_list):
        label = f"{n['nama']} + {l['nama']} + {s['nama']} + {b['nama']} + {m['nama']}"
        combo = {
            'label':   label,
            'nasi':    n['nama'],
            'lauk':    l['nama'],
            'sayur':   s['nama'],
            'buah':    b['nama'],
            'minuman': m['nama'],
        }
        for crit in CRITERIA:
            combo[crit] = (n.get(crit, 0) + l.get(crit, 0) +
                           s.get(crit, 0) + b.get(crit, 0) + m.get(crit, 0))
        combos.append(combo)
    return combos


def single_combination(nasi, lauk, sayur, buah, minuman) -> dict:
    items = [nasi, lauk, sayur, buah, minuman]
    label = " + ".join(i['nama'] for i in items)
    combo = {
        'label':   label,
        'nasi':    nasi['nama'],
        'lauk':    lauk['nama'],
        'sayur':   sayur['nama'],
        'buah':    buah['nama'],
        'minuman': minuman['nama'],
    }
    for crit in CRITERIA:
        combo[crit] = sum(i.get(crit, 0) for i in items)
    return combo


def log_pipeline(kelas_kmkk: str, bobot: dict, saw_ranked: list, user_data: dict):
    """Log pipeline KMKK -> AHP -> SAW ke console untuk debugging."""
    print("\n" + "="*60)
    print(f"[PIPELINE] Kelas KMKK  : {kelas_kmkk}")
    print(f"[PIPELINE] User        : {user_data.get('nama')} | Penyakit: {user_data.get('kondisi_penyakit')}")
    print(f"[PIPELINE] Bobot AHP   : { {k: round(v,4) for k,v in bobot.items()} }")
    print(f"[PIPELINE] Total Combo : {len(saw_ranked)}")
    if saw_ranked:
        top = saw_ranked[0]
        print(f"[PIPELINE] SAW #1      : {top['label']} -> {top['skor_saw']}")
    print("="*60 + "\n")


def get_pipeline_summary(kelas_kmkk: str, bobot: dict, saw_ranked: list) -> dict:
    """Return ringkasan pipeline untuk ditampilkan di template."""
    return {
        'kelas_kmkk':  kelas_kmkk,
        'bobot':       bobot,
        'total_combo': len(saw_ranked),
        'top1_label':  saw_ranked[0]['label'] if saw_ranked else '-',
        'top1_skor':   saw_ranked[0]['skor_saw'] if saw_ranked else 0,
    }