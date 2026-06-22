"""
KMKK - Kerangka Model Keputusan Komprehensif
Metode: Bayes Classification 
Tujuan: Mengelompokkan kebutuhan sarapan user berdasarkan profil kesehatan
"""

import numpy as np



# Prior probability tiap kelas (P(Kelas))
# Berdasarkan distribusi umum populasi pengguna

PRIOR = {
    'Diet Sehat':    0.35,
    'Energi Tinggi': 0.35,
    'Seimbang':      0.30,
}


# Likelihood Table P(Fitur | Kelas)
# Setiap fitur memiliki nilai likelihood terhadap masing-masing kelas

LIKELIHOOD = {
    # umur: <18, 18-35, 36-50, >50
    'umur': {
        'Diet Sehat':    {'<18': 0.10, '18-35': 0.30, '36-50': 0.40, '>50': 0.20},
        'Energi Tinggi': {'<18': 0.25, '18-35': 0.45, '36-50': 0.20, '>50': 0.10},
        'Seimbang':      {'<18': 0.20, '18-35': 0.35, '36-50': 0.30, '>50': 0.15},
    },
    # aktivitas_harian: ringan, sedang, berat
    'aktivitas_harian': {
        'Diet Sehat':    {'ringan': 0.45, 'sedang': 0.35, 'berat': 0.20},
        'Energi Tinggi': {'ringan': 0.15, 'sedang': 0.35, 'berat': 0.50},
        'Seimbang':      {'ringan': 0.30, 'sedang': 0.45, 'berat': 0.25},
    },
    # target_kesehatan: diet, energi, seimbang
    'target_kesehatan': {
        'Diet Sehat':    {'diet': 0.65, 'energi': 0.10, 'seimbang': 0.25},
        'Energi Tinggi': {'diet': 0.10, 'energi': 0.65, 'seimbang': 0.25},
        'Seimbang':      {'diet': 0.25, 'energi': 0.25, 'seimbang': 0.50},
    },
    # kondisi_tubuh: normal, kurus, gemuk, atletis
    'kondisi_tubuh': {
        'Diet Sehat':    {'normal': 0.25, 'kurus': 0.10, 'gemuk': 0.50, 'atletis': 0.15},
        'Energi Tinggi': {'normal': 0.25, 'kurus': 0.35, 'gemuk': 0.10, 'atletis': 0.30},
        'Seimbang':      {'normal': 0.40, 'kurus': 0.20, 'gemuk': 0.20, 'atletis': 0.20},
    },
    # waktu_aktivitas: pagi, siang, malam
    'waktu_aktivitas': {
        'Diet Sehat':    {'pagi': 0.30, 'siang': 0.40, 'malam': 0.30},
        'Energi Tinggi': {'pagi': 0.50, 'siang': 0.35, 'malam': 0.15},
        'Seimbang':      {'pagi': 0.35, 'siang': 0.40, 'malam': 0.25},
    },
    # preferensi_makanan: semua, vegetarian, non_vegetarian
    'preferensi_makanan': {
        'Diet Sehat':    {'semua': 0.40, 'vegetarian': 0.40, 'non_vegetarian': 0.20},
        'Energi Tinggi': {'semua': 0.45, 'vegetarian': 0.15, 'non_vegetarian': 0.40},
        'Seimbang':      {'semua': 0.50, 'vegetarian': 0.25, 'non_vegetarian': 0.25},
    },
}


def _get_umur_bucket(umur: int) -> str:
    if umur < 18:
        return '<18'
    elif umur <= 35:
        return '18-35'
    elif umur <= 50:
        return '36-50'
    else:
        return '>50'


def classify(user_data: dict) -> dict:
    """
    Bayes Classification (bukan Naive Bayes).
    Menggunakan joint probability dengan log-sum untuk stabilitas numerik.

    P(Kelas | Data) ∝ P(Kelas) × ∏ P(Fitur_i | Kelas)

    Parameter
    ----------
    user_data : dict
        Kunci: umur, aktivitas_harian, target_kesehatan,
               kondisi_tubuh, waktu_aktivitas, preferensi_makanan

    Return
    ------
    dict berisi:
        kelas_kmkk      : str   – kelas terpilih
        probabilitas    : dict  – prob ternormalisasi tiap kelas
        log_posterior   : dict  – log posterior sebelum normalisasi
    """
    umur_bucket = _get_umur_bucket(int(user_data['umur']))

    log_posterior = {}
    for kelas, prior_val in PRIOR.items():
        log_p = np.log(prior_val)

        # P(umur | kelas)
        log_p += np.log(LIKELIHOOD['umur'][kelas].get(umur_bucket, 1e-6))

        # P(aktivitas | kelas)
        log_p += np.log(LIKELIHOOD['aktivitas_harian'][kelas].get(
            user_data['aktivitas_harian'], 1e-6))

        # P(target | kelas)
        log_p += np.log(LIKELIHOOD['target_kesehatan'][kelas].get(
            user_data['target_kesehatan'], 1e-6))

        # P(kondisi | kelas)
        log_p += np.log(LIKELIHOOD['kondisi_tubuh'][kelas].get(
            user_data['kondisi_tubuh'], 1e-6))

        # P(waktu | kelas)
        log_p += np.log(LIKELIHOOD['waktu_aktivitas'][kelas].get(
            user_data['waktu_aktivitas'], 1e-6))

        # P(preferensi | kelas)
        log_p += np.log(LIKELIHOOD['preferensi_makanan'][kelas].get(
            user_data['preferensi_makanan'], 1e-6))

        log_posterior[kelas] = log_p

    # Normalisasi menggunakan log-sum-exp trick (numerically stable)
    max_log = max(log_posterior.values())
    exp_vals = {k: np.exp(v - max_log) for k, v in log_posterior.items()}
    total = sum(exp_vals.values())
    probabilitas = {k: round(v / total, 4) for k, v in exp_vals.items()}

    kelas_kmkk = max(probabilitas, key=probabilitas.get)

    return {
        'kelas_kmkk':   kelas_kmkk,
        'probabilitas': probabilitas,
        'log_posterior': {k: round(v, 4) for k, v in log_posterior.items()},
    }
