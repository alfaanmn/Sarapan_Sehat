"""
AHP - Analytical Hierarchy Process
Tujuan: Menghasilkan bobot kriteria nutrisi berdasarkan kelas KMKK
Kriteria: kalori, protein, lemak, karbohidrat, serat, vitamin
"""

import numpy as np

CRITERIA = ['kalori', 'protein', 'lemak', 'karbohidrat', 'serat', 'vitamin']


# Pairwise Comparison Matrix per kelas KMKK
# Skala Saaty 1-9
# Baris & Kolom: kalori, protein, lemak, karbohidrat, serat, vitamin

PAIRWISE_MATRICES = {
    'Diet Sehat': np.array([
        # kalori  protein  lemak   karbo   serat   vitamin
        [1,       1/3,     3,      1/3,    1/5,    1/3],  # kalori
        [3,       1,       5,      2,      1/3,    1],    # protein
        [1/3,     1/5,     1,      1/5,    1/7,    1/5],  # lemak   (ditekan)
        [3,       1/2,     5,      1,      1/3,    1],    # karbohidrat
        [5,       3,       7,      3,      1,      3],    # serat   (diprioritaskan)
        [3,       1,       5,      1,      1/3,    1],    # vitamin
    ], dtype=float),

    'Energi Tinggi': np.array([
        # kalori  protein  lemak   karbo   serat   vitamin
        [1,       1/2,     2,      1/2,    3,      1],    # kalori
        [2,       1,       3,      1/2,    5,      2],    # protein (diprioritaskan)
        [1/2,     1/3,     1,      1/3,    2,      1/2],  # lemak
        [2,       2,       3,      1,      5,      2],    # karbohidrat (diprioritaskan)
        [1/3,     1/5,     1/2,    1/5,    1,      1/3],  # serat
        [1,       1/2,     2,      1/2,    3,      1],    # vitamin
    ], dtype=float),

    'Seimbang': np.array([
        # kalori  protein  lemak   karbo   serat   vitamin
        [1,       1,       1,      1,      1,      1],    # kalori
        [1,       1,       1,      1,      1,      1],    # protein
        [1,       1,       1,      1,      1,      1],    # lemak
        [1,       1,       1,      1,      1,      1],    # karbohidrat
        [1,       1,       1,      1,      1,      1],    # serat
        [1,       1,       1,      1,      1,      1],    # vitamin
    ], dtype=float),
}

# Random Index (RI) untuk n=1..10
RANDOM_INDEX = {1: 0.00, 2: 0.00, 3: 0.58, 4: 0.90,
                5: 1.12, 6: 1.24, 7: 1.32, 8: 1.41,
                9: 1.45, 10: 1.49}


def _compute_weights(matrix: np.ndarray) -> tuple:
    """
    Hitung bobot eigen vector & Consistency Ratio.

    Return: (weights_dict, cr)
    """
    n = matrix.shape[0]

    # Normalisasi: bagi tiap kolom dengan jumlah kolom
    col_sums = matrix.sum(axis=0)
    norm = matrix / col_sums

    # Bobot = rata-rata tiap baris
    weights = norm.mean(axis=1)

    # Consistency check
    weighted_sum = matrix @ weights
    lambda_max = np.mean(weighted_sum / weights)

    ci = (lambda_max - n) / (n - 1) if n > 1 else 0.0
    ri = RANDOM_INDEX.get(n, 1.49)
    cr = ci / ri if ri > 0 else 0.0

    return weights, round(cr, 4)


def compute_ahp(kelas_kmkk: str) -> dict:
    """
    Hitung bobot AHP berdasarkan kelas KMKK.

    Parameter
    ----------
    kelas_kmkk : str  ('Diet Sehat' | 'Energi Tinggi' | 'Seimbang')

    Return
    ------
    dict:
        bobot       : dict  – {kriteria: bobot}
        cr          : float – Consistency Ratio
        konsisten   : bool  – CR < 0.10
        kelas       : str
    """
    matrix = PAIRWISE_MATRICES.get(kelas_kmkk, PAIRWISE_MATRICES['Seimbang'])
    weights, cr = _compute_weights(matrix)

    bobot = {CRITERIA[i]: round(float(weights[i]), 4) for i in range(len(CRITERIA))}

    return {
        'bobot':     bobot,
        'cr':        cr,
        'konsisten': cr < 0.10,
        'kelas':     kelas_kmkk,
    }
