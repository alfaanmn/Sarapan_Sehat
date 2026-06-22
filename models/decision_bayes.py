"""
Bayes Decision Evaluation
Tujuan: Evaluasi akhir menu berdasarkan kelas KMKK
        – penalti/bonus otomatis, risk level, skor final
"""

import numpy as np


# Threshold nutrisi per kelas (referensi per sajian sarapan)

THRESHOLDS = {
    'Diet Sehat': {
        'kalori':      {'max': 400},
        'lemak':       {'max': 15},
        'serat':       {'min': 8},
        'protein':     {'min': 15},
        'karbohidrat': {'max': 55},
        'vitamin':     {'min': 5},
    },
    'Energi Tinggi': {
        'kalori':      {'min': 450},
        'protein':     {'min': 25},
        'karbohidrat': {'min': 50},
        'lemak':       {'max': 25},
        'serat':       {'min': 4},
        'vitamin':     {'min': 4},
    },
    'Seimbang': {
        'kalori':      {'min': 300, 'max': 500},
        'protein':     {'min': 15,  'max': 35},
        'lemak':       {'min': 5,   'max': 20},
        'karbohidrat': {'min': 40,  'max': 70},
        'serat':       {'min': 5},
        'vitamin':     {'min': 4},
    },
}


# Penalty / Bonus magnitude

PENALTY  = 0.08   # pengurangan skor per pelanggaran
BONUS    = 0.05   # penambahan skor per kriteria terpenuhi


def _check_criteria(nutrisi: dict, kelas: str) -> tuple:
    """
    Periksa apakah nilai nutrisi memenuhi threshold kelas.
    Return: (violations: int, bonuses: int, details: list)
    """
    thresh = THRESHOLDS.get(kelas, THRESHOLDS['Seimbang'])
    violations = 0
    bonuses    = 0
    details    = []

    for crit, limits in thresh.items():
        val = nutrisi.get(crit, 0)
        passed = True

        if 'max' in limits and val > limits['max']:
            violations += 1
            passed = False
            details.append({'kriteria': crit, 'status': 'PENALTY',
                             'nilai': val, 'batas': f"max {limits['max']}"})
        if 'min' in limits and val < limits['min']:
            violations += 1
            passed = False
            details.append({'kriteria': crit, 'status': 'PENALTY',
                             'nilai': val, 'batas': f"min {limits['min']}"})
        if passed:
            bonuses += 1
            if 'min' in limits and 'max' in limits:
                batas_desc = f"{limits['min']} - {limits['max']}"
            elif 'min' in limits:
                batas_desc = f"min {limits['min']}"
            elif 'max' in limits:
                batas_desc = f"max {limits['max']}"
            else:
                batas_desc = "OK"
            details.append({'kriteria': crit, 'status': 'BONUS',
                             'nilai': val, 'batas': batas_desc})

    return violations, bonuses, details


def evaluate(ranked_menus: list, kelas_kmkk: str, top_n: int = 5) -> list:
    """
    Evaluasi & penyesuaian skor final dari hasil SAW.

    Parameter
    ----------
    ranked_menus : list – hasil rank_menus() dari saw_model
    kelas_kmkk   : str
    top_n        : int  – jumlah rekomendasi yang dikembalikan

    Return
    ------
    list of dict (top_n):
        label, skor_saw, skor_final, risk_level,
        violations, bonuses, details, ranking_final,
        nasi, lauk, sayur, buah, minuman, nutrisi
    """
    results = []

    for item in ranked_menus:
        nutrisi   = item['nutrisi']
        skor_saw  = item['skor_saw']

        violations, bonuses, details = _check_criteria(nutrisi, kelas_kmkk)

        # Penyesuaian skor
        adjustment = (bonuses * BONUS) - (violations * PENALTY)
        skor_final = round(np.clip(skor_saw + adjustment, 0.0, 1.0), 4)

        # Risk level
        if violations == 0:
            risk_level = 'Rendah'
        elif violations <= 2:
            risk_level = 'Sedang'
        else:
            risk_level = 'Tinggi'

        results.append({
            'label':        item['label'],
            'skor_saw':     skor_saw,
            'skor_final':   skor_final,
            'risk_level':   risk_level,
            'violations':   violations,
            'bonuses':      bonuses,
            'details':      details,
            'nutrisi':      nutrisi,
            # komponen menu (jika tersedia dari saw_model)
            'nasi':    item.get('nasi', '-'),
            'lauk':    item.get('lauk', '-'),
            'sayur':   item.get('sayur', '-'),
            'buah':    item.get('buah', '-'),
            'minuman': item.get('minuman', '-'),
        })

    # Urutkan berdasarkan skor_final
    results.sort(key=lambda x: x['skor_final'], reverse=True)
    for rank, item in enumerate(results, start=1):
        item['ranking_final'] = rank

    return results[:top_n]
