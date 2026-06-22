"""
kmkk_model.py — KMKK: Keputusan Multi Kriteria Kelompok Kualitatif
==========================================================================
Metodologi: Yager (1993) — Non-Numeric Multi-Criteria Multi-Person Decision Making
Referensi  : Model_KMKK_-_7.pdf — Prodi Ilmu Komputer Universitas Pakuan 2024

Pipeline (sesuai PDF hal. 18–27):
  1. Setiap pakar memberi penilaian kualitatif (S1–S7) per kelas-per-kriteria
  2. Skor tiap pakar dihitung dengan prinsip MINIMAX:
        Pir = Min_j [ Max(Neg(Ij), Pir_j) ]
        ^ operator ⊕ dalam PDF = Max (bukan Min)
  3. Skor tiap kelas diagregasi lintas pakar dengan OWA (MAXIMIN):
        Pi  = Max_k [ Min(Q(k), Bk) ]
  4. Kelas dengan skor Pi tertinggi = kelas terpilih

Operator (sesuai PDF hal. 15):
  - ⊕ = Max(Si, Sj) = Si jika Si >= Sj
  - ⊗ = Min(Si, Sj) = Sj jika Sj <= Si
  - Neg(Si) = S(q-i+1)

Skala Kualitatif (q = 7):
  S1 = BS  (Buruk Sekali)
  S2 = SK  (Sangat Kurang)
  S3 = K   (Kurang)
  S4 = Sd  (Sedang)
  S5 = B   (Baik)
  S6 = SB  (Sangat Baik)
  S7 = S   (Sempurna)
"""

# ─────────────────────────────────────────────────────────────────────────────
# Konstanta skala
# ─────────────────────────────────────────────────────────────────────────────
Q = 7  # jumlah skala

SCALE_IDX = {'BS': 1, 'SK': 2, 'K': 3, 'Sd': 4, 'B': 5, 'SB': 6, 'S': 7}
SCALE_LBL = {v: k for k, v in SCALE_IDX.items()}

KELAS_LIST = ['Diet Sehat', 'Energi Tinggi', 'Seimbang']

# ─────────────────────────────────────────────────────────────────────────────
# Bobot Kriteria (Ij) — berlaku untuk semua pakar
# C1=Aktivitas, C2=Target, C3=Kondisi, C4=Umur, C5=Waktu, C6=Preferensi, C7=Penyakit
# ─────────────────────────────────────────────────────────────────────────────
BOBOT_KRITERIA = {
    'C1_aktivitas':    'SB',   # S6
    'C2_target':       'S',    # S7
    'C3_kondisi':      'SB',   # S6
    'C4_umur':         'B',    # S5
    'C5_waktu':        'Sd',   # S4
    'C6_preferensi':   'K',    # S3
    'C7_penyakit':     'S',    # S7 — kriteria penyakit bobot tertinggi (baru)
}

# ─────────────────────────────────────────────────────────────────────────────
# Operator dasar — sesuai PDF hal.15
# ─────────────────────────────────────────────────────────────────────────────

def neg(label: str) -> str:
    """Neg(Si) = S(q-i+1)  →  kebalikan skala (PDF hal.18-19)."""
    i = SCALE_IDX[label]
    return SCALE_LBL[Q - i + 1]


def s_max(a: str, b: str) -> str:
    """
    Operator ⊕ (PDF hal.15): Max(Si, Sj) = Si jika Si >= Sj.
    Digunakan di dalam Minimax: Max(Neg(Ij), Pir_j)
    """
    return a if SCALE_IDX[a] >= SCALE_IDX[b] else b


def s_min(a: str, b: str) -> str:
    """
    Operator ⊗ (PDF hal.15): Min(Si, Sj) = Sj jika Sj <= Si.
    Digunakan di dalam Minimax: Min dari semua Max; dan OWA: Min(Q(k), Bk)
    """
    return a if SCALE_IDX[a] <= SCALE_IDX[b] else b


# ─────────────────────────────────────────────────────────────────────────────
# Tabel Penilaian per Pakar
# Format: EXPERT[n][kriteria][nilai_user][kelas] = label_skala
# ─────────────────────────────────────────────────────────────────────────────

# PK1 — Ahli Gizi (fokus keseimbangan nutrisi)
PK1 = {
    'C1_aktivitas': {
        'ringan': {'Diet Sehat': 'SB', 'Energi Tinggi': 'K',  'Seimbang': 'B' },
        'sedang':  {'Diet Sehat': 'B',  'Energi Tinggi': 'B',  'Seimbang': 'SB'},
        'berat':   {'Diet Sehat': 'K',  'Energi Tinggi': 'S',  'Seimbang': 'B' },
    },
    'C2_target': {
        'diet':     {'Diet Sehat': 'S',  'Energi Tinggi': 'SK', 'Seimbang': 'Sd'},
        'energi':   {'Diet Sehat': 'SK', 'Energi Tinggi': 'S',  'Seimbang': 'Sd'},
        'seimbang': {'Diet Sehat': 'B',  'Energi Tinggi': 'B',  'Seimbang': 'S' },
    },
    'C3_kondisi': {
        'gemuk':   {'Diet Sehat': 'S',  'Energi Tinggi': 'SK', 'Seimbang': 'Sd'},
        'kurus':   {'Diet Sehat': 'SK', 'Energi Tinggi': 'S',  'Seimbang': 'Sd'},
        'atletis': {'Diet Sehat': 'Sd', 'Energi Tinggi': 'SB', 'Seimbang': 'B' },
        'normal':  {'Diet Sehat': 'B',  'Energi Tinggi': 'Sd', 'Seimbang': 'S' },
    },
    'C4_umur': {
        '<18':   {'Diet Sehat': 'Sd', 'Energi Tinggi': 'B',  'Seimbang': 'SB'},
        '18-35': {'Diet Sehat': 'B',  'Energi Tinggi': 'SB', 'Seimbang': 'B' },
        '36-50': {'Diet Sehat': 'SB', 'Energi Tinggi': 'Sd', 'Seimbang': 'B' },
        '>50':   {'Diet Sehat': 'S',  'Energi Tinggi': 'K',  'Seimbang': 'SB'},
    },
    'C5_waktu': {
        'pagi':  {'Diet Sehat': 'B',  'Energi Tinggi': 'SB', 'Seimbang': 'B' },
        'siang': {'Diet Sehat': 'B',  'Energi Tinggi': 'Sd', 'Seimbang': 'B' },
        'malam': {'Diet Sehat': 'SB', 'Energi Tinggi': 'K',  'Seimbang': 'Sd'},
    },
    'C6_preferensi': {
        'vegetarian':     {'Diet Sehat': 'SB', 'Energi Tinggi': 'Sd', 'Seimbang': 'B' },
        'non_vegetarian': {'Diet Sehat': 'Sd', 'Energi Tinggi': 'SB', 'Seimbang': 'B' },
        'semua':          {'Diet Sehat': 'B',  'Energi Tinggi': 'B',  'Seimbang': 'SB'},
    },
    # C7 penyakit: penilaian kecocokan kelas berdasarkan kondisi penyakit
    'C7_penyakit': {
        'tidak_ada':   {'Diet Sehat': 'B',  'Energi Tinggi': 'B',  'Seimbang': 'S' },
        'diabetes':    {'Diet Sehat': 'S',  'Energi Tinggi': 'BS', 'Seimbang': 'B' },
        'hipertensi':  {'Diet Sehat': 'SB', 'Energi Tinggi': 'K',  'Seimbang': 'B' },
        'kolesterol':  {'Diet Sehat': 'S',  'Energi Tinggi': 'SK', 'Seimbang': 'B' },
        'asam_urat':   {'Diet Sehat': 'SB', 'Energi Tinggi': 'K',  'Seimbang': 'B' },
        'maag':        {'Diet Sehat': 'B',  'Energi Tinggi': 'Sd', 'Seimbang': 'SB'},
        'anemia':      {'Diet Sehat': 'Sd', 'Energi Tinggi': 'SB', 'Seimbang': 'B' },
    },
}

# PK2 — Dokter Umum (fokus risiko medis, lebih konservatif)
PK2 = {
    'C1_aktivitas': {
        'ringan': {'Diet Sehat': 'S',  'Energi Tinggi': 'SK', 'Seimbang': 'Sd'},
        'sedang':  {'Diet Sehat': 'Sd', 'Energi Tinggi': 'B',  'Seimbang': 'SB'},
        'berat':   {'Diet Sehat': 'SK', 'Energi Tinggi': 'SB', 'Seimbang': 'B' },
    },
    'C2_target': {
        'diet':     {'Diet Sehat': 'S',  'Energi Tinggi': 'BS', 'Seimbang': 'K' },
        'energi':   {'Diet Sehat': 'BS', 'Energi Tinggi': 'S',  'Seimbang': 'K' },
        'seimbang': {'Diet Sehat': 'B',  'Energi Tinggi': 'Sd', 'Seimbang': 'S' },
    },
    'C3_kondisi': {
        'gemuk':   {'Diet Sehat': 'S',  'Energi Tinggi': 'BS', 'Seimbang': 'K' },
        'kurus':   {'Diet Sehat': 'K',  'Energi Tinggi': 'SB', 'Seimbang': 'B' },
        'atletis': {'Diet Sehat': 'B',  'Energi Tinggi': 'S',  'Seimbang': 'SB'},
        'normal':  {'Diet Sehat': 'SB', 'Energi Tinggi': 'B',  'Seimbang': 'S' },
    },
    'C4_umur': {
        '<18':   {'Diet Sehat': 'K',  'Energi Tinggi': 'Sd', 'Seimbang': 'S' },
        '18-35': {'Diet Sehat': 'Sd', 'Energi Tinggi': 'S',  'Seimbang': 'B' },
        '36-50': {'Diet Sehat': 'S',  'Energi Tinggi': 'K',  'Seimbang': 'SB'},
        '>50':   {'Diet Sehat': 'S',  'Energi Tinggi': 'SK', 'Seimbang': 'S' },
    },
    'C5_waktu': {
        'pagi':  {'Diet Sehat': 'Sd', 'Energi Tinggi': 'S',  'Seimbang': 'B' },
        'siang': {'Diet Sehat': 'B',  'Energi Tinggi': 'B',  'Seimbang': 'SB'},
        'malam': {'Diet Sehat': 'SB', 'Energi Tinggi': 'SK', 'Seimbang': 'B' },
    },
    'C6_preferensi': {
        'vegetarian':     {'Diet Sehat': 'S',  'Energi Tinggi': 'K',  'Seimbang': 'B' },
        'non_vegetarian': {'Diet Sehat': 'B',  'Energi Tinggi': 'SB', 'Seimbang': 'Sd'},
        'semua':          {'Diet Sehat': 'SB', 'Energi Tinggi': 'SB', 'Seimbang': 'S' },
    },
    'C7_penyakit': {
        'tidak_ada':   {'Diet Sehat': 'B',  'Energi Tinggi': 'SB', 'Seimbang': 'S' },
        'diabetes':    {'Diet Sehat': 'S',  'Energi Tinggi': 'BS', 'Seimbang': 'SB'},
        'hipertensi':  {'Diet Sehat': 'S',  'Energi Tinggi': 'SK', 'Seimbang': 'SB'},
        'kolesterol':  {'Diet Sehat': 'SB', 'Energi Tinggi': 'BS', 'Seimbang': 'B' },
        'asam_urat':   {'Diet Sehat': 'SB', 'Energi Tinggi': 'SK', 'Seimbang': 'B' },
        'maag':        {'Diet Sehat': 'Sd', 'Energi Tinggi': 'K',  'Seimbang': 'SB'},
        'anemia':      {'Diet Sehat': 'K',  'Energi Tinggi': 'S',  'Seimbang': 'B' },
    },
}

# PK3 — Pelatih Kebugaran (fokus performa & energi aktivitas)
PK3 = {
    'C1_aktivitas': {
        'ringan': {'Diet Sehat': 'SB', 'Energi Tinggi': 'SK', 'Seimbang': 'B' },
        'sedang':  {'Diet Sehat': 'B',  'Energi Tinggi': 'SB', 'Seimbang': 'S' },
        'berat':   {'Diet Sehat': 'SK', 'Energi Tinggi': 'S',  'Seimbang': 'B' },
    },
    'C2_target': {
        'diet':     {'Diet Sehat': 'S',  'Energi Tinggi': 'K',  'Seimbang': 'B' },
        'energi':   {'Diet Sehat': 'K',  'Energi Tinggi': 'S',  'Seimbang': 'B' },
        'seimbang': {'Diet Sehat': 'Sd', 'Energi Tinggi': 'Sd', 'Seimbang': 'S' },
    },
    'C3_kondisi': {
        'gemuk':   {'Diet Sehat': 'SB', 'Energi Tinggi': 'K',  'Seimbang': 'B' },
        'kurus':   {'Diet Sehat': 'K',  'Energi Tinggi': 'S',  'Seimbang': 'B' },
        'atletis': {'Diet Sehat': 'B',  'Energi Tinggi': 'S',  'Seimbang': 'SB'},
        'normal':  {'Diet Sehat': 'B',  'Energi Tinggi': 'B',  'Seimbang': 'S' },
    },
    'C4_umur': {
        '<18':   {'Diet Sehat': 'Sd', 'Energi Tinggi': 'SB', 'Seimbang': 'S' },
        '18-35': {'Diet Sehat': 'B',  'Energi Tinggi': 'S',  'Seimbang': 'SB'},
        '36-50': {'Diet Sehat': 'SB', 'Energi Tinggi': 'B',  'Seimbang': 'S' },
        '>50':   {'Diet Sehat': 'S',  'Energi Tinggi': 'SK', 'Seimbang': 'SB'},
    },
    'C5_waktu': {
        'pagi':  {'Diet Sehat': 'B',  'Energi Tinggi': 'S',  'Seimbang': 'SB'},
        'siang': {'Diet Sehat': 'Sd', 'Energi Tinggi': 'B',  'Seimbang': 'SB'},
        'malam': {'Diet Sehat': 'S',  'Energi Tinggi': 'K',  'Seimbang': 'B' },
    },
    'C6_preferensi': {
        'vegetarian':     {'Diet Sehat': 'SB', 'Energi Tinggi': 'K',  'Seimbang': 'S' },
        'non_vegetarian': {'Diet Sehat': 'K',  'Energi Tinggi': 'SB', 'Seimbang': 'B' },
        'semua':          {'Diet Sehat': 'B',  'Energi Tinggi': 'SB', 'Seimbang': 'S' },
    },
    'C7_penyakit': {
        'tidak_ada':   {'Diet Sehat': 'Sd', 'Energi Tinggi': 'SB', 'Seimbang': 'S' },
        'diabetes':    {'Diet Sehat': 'SB', 'Energi Tinggi': 'BS', 'Seimbang': 'B' },
        'hipertensi':  {'Diet Sehat': 'B',  'Energi Tinggi': 'K',  'Seimbang': 'SB'},
        'kolesterol':  {'Diet Sehat': 'SB', 'Energi Tinggi': 'SK', 'Seimbang': 'B' },
        'asam_urat':   {'Diet Sehat': 'B',  'Energi Tinggi': 'K',  'Seimbang': 'SB'},
        'maag':        {'Diet Sehat': 'B',  'Energi Tinggi': 'Sd', 'Seimbang': 'SB'},
        'anemia':      {'Diet Sehat': 'Sd', 'Energi Tinggi': 'SB', 'Seimbang': 'B' },
    },
}

EXPERTS = {
    'PK1 (Ahli Gizi)':          PK1,
    'PK2 (Dokter Umum)':        PK2,
    'PK3 (Pelatih Kebugaran)':  PK3,
}


# ─────────────────────────────────────────────────────────────────────────────
# STEP 1 — Minimax per pakar
# Pir = Min_j [ Max(Neg(Ij), Pir_j) ]   ← ⊕=Max, ⊗=Min (PDF hal.18)
# ─────────────────────────────────────────────────────────────────────────────

def minimax_score(bobot: dict, penilaian: dict) -> tuple:
    """
    Hitung skor satu kelas dari satu pakar menggunakan prinsip Minimax.

    Formula (PDF hal.18):
        Pir = Min_j [ Max(Neg(Ij), Pir_j) ]
        - Neg(Ij) = negasi bobot kriteria ke-j
        - Pir_j   = nilai penilaian pakar r untuk kriteria j
        - Max(Neg(Ij), Pir_j) = operator ⊕ (PDF hal.15)
        - Min dari semua hasil Max = operator ⊗ (PDF hal.15)

    bobot     : {kriteria: label_skala}
    penilaian : {kriteria: label_skala}  — nilai pakar untuk kelas ini
    """
    hasil_per_kriteria = {}
    for k in bobot:
        if k not in penilaian:
            continue
        neg_bobot = neg(bobot[k])         # Neg(Ij)
        nilai     = penilaian[k]           # Pir_j
        # Operator ⊕ = Max (sesuai PDF hal.15)
        max_val   = s_max(neg_bobot, nilai)  # Max(Neg(Ij), Pir_j)
        hasil_per_kriteria[k] = {
            'bobot':     bobot[k],
            'neg_bobot': neg_bobot,
            'nilai':     nilai,
            'Max(Neg(Ij),Pij)': max_val,  # nama field diperjelaskan
        }
    # Operator ⊗ = Min dari semua Max(Neg(Ij), Pir_j)
    all_max = [hasil_per_kriteria[k]['Max(Neg(Ij),Pij)'] for k in hasil_per_kriteria]
    if not all_max:
        return 'Sd', {}
    skor = all_max[0]
    for v in all_max[1:]:
        skor = s_min(skor, v)   # operator ⊗ = Min
    return skor, hasil_per_kriteria


# ─────────────────────────────────────────────────────────────────────────────
# STEP 2 — OWA Aggregation (Maximin)
# Pi = Max_k [ Min(Q(k), Bk) ]   (PDF hal.25)
# b(k) = int[1 + k*(q-1)/r]      (PDF hal.23)
# ─────────────────────────────────────────────────────────────────────────────

def compute_Q(r: int, q: int = Q) -> dict:
    """Hitung fungsi kuantifier Q untuk r pakar (PDF hal.23-24)."""
    result = {}
    for k in range(r + 1):
        bk = int(1 + k * (q - 1) / r)
        bk = min(bk, q)
        result[k] = SCALE_LBL[bk]
    return result


def owa_aggregate(scores: list, r: int, q: int = Q) -> tuple:
    """
    Agregasi skor r pakar untuk 1 kelas menggunakan OWA Maximin (PDF hal.25-27).

    Langkah:
      1. Urutkan Pir secara menurun → B1 >= B2 >= ... >= Br
      2. Pi = Max_j=1..r [ Min(Q(j), Bj) ]  — operator ⊕=Max, ⊗=Min

    scores : list of label_skala dari setiap pakar (tidak terurut)
    Returns: (skor_akhir, detail_list, Q_func, sorted_B)
    """
    # Urutkan menurun (Bj)
    sorted_scores = sorted(scores, key=lambda x: SCALE_IDX[x], reverse=True)
    Q_func = compute_Q(r, q)

    detail = []
    for j, bj in enumerate(sorted_scores, start=1):
        qj  = Q_func[j]
        # operator ⊗ = Min(Q(j), Bj)
        val = s_min(qj, bj)
        detail.append({
            'j': j, 'Bj': bj, 'Qj': qj, 'Min(Qj,Bj)': val
        })

    # operator ⊕ = Max dari semua Min(Q(j), Bj)
    all_min = [d['Min(Qj,Bj)'] for d in detail]
    skor = all_min[0]
    for v in all_min[1:]:
        skor = s_max(skor, v)   # operator ⊕ = Max

    return skor, detail, Q_func, sorted_scores


# ─────────────────────────────────────────────────────────────────────────────
# Mapping user input → nilai kriteria
# ─────────────────────────────────────────────────────────────────────────────

def _umur_bucket(umur: int) -> str:
    if umur < 18:    return '<18'
    elif umur <= 35: return '18-35'
    elif umur <= 50: return '36-50'
    else:            return '>50'


def _get_penyakit_score(expert_penyakit_dict, penyakit_str, kelas):
    if not penyakit_str or penyakit_str == 'tidak_ada':
        return expert_penyakit_dict['tidak_ada'][kelas]
    
    parts = [p.strip() for p in penyakit_str.split(',') if p.strip()]
    if not parts:
        return expert_penyakit_dict['tidak_ada'][kelas]
    
    scores = []
    for p in parts:
        score_dict = expert_penyakit_dict.get(p)
        if score_dict:
            scores.append(score_dict[kelas])
        else:
            scores.append(expert_penyakit_dict['tidak_ada'][kelas])
            
    if not scores:
        return expert_penyakit_dict['tidak_ada'][kelas]
    return min(scores, key=lambda x: SCALE_IDX[x])


def _get_penilaian(expert_table: dict, user_data: dict, kelas: str) -> dict:
    """Ekstrak penilaian satu pakar untuk satu kelas berdasarkan input user."""
    umur_b   = _umur_bucket(int(user_data['umur']))
    penyakit = user_data.get('kondisi_penyakit', 'tidak_ada')
    return {
        'C1_aktivitas':  expert_table['C1_aktivitas'][user_data['aktivitas_harian']][kelas],
        'C2_target':     expert_table['C2_target'][user_data['target_kesehatan']][kelas],
        'C3_kondisi':    expert_table['C3_kondisi'][user_data['kondisi_tubuh']][kelas],
        'C4_umur':       expert_table['C4_umur'][umur_b][kelas],
        'C5_waktu':      expert_table['C5_waktu'][user_data['waktu_aktivitas']][kelas],
        'C6_preferensi': expert_table['C6_preferensi'][user_data['preferensi_makanan']][kelas],
        'C7_penyakit':   _get_penyakit_score(expert_table['C7_penyakit'], penyakit, kelas),
    }


# ─────────────────────────────────────────────────────────────────────────────
# Main classify function
# ─────────────────────────────────────────────────────────────────────────────

def classify(user_data: dict) -> dict:
    """
    Klasifikasi KMKK kualitatif menggunakan metodologi Yager (1993).

    Returns dict berisi semua detail untuk ditampilkan di UI.
    """
    r = len(EXPERTS)

    skor_pakar = {}   # {pakar: {kelas: label}}
    detail_mm  = {}   # {pakar: {kelas: detail_per_kriteria}}

    for nama_pk, tabel in EXPERTS.items():
        skor_pakar[nama_pk] = {}
        detail_mm[nama_pk]  = {}
        for kelas in KELAS_LIST:
            penilaian = _get_penilaian(tabel, user_data, kelas)
            skor, detail = minimax_score(BOBOT_KRITERIA, penilaian)
            skor_pakar[nama_pk][kelas] = skor
            detail_mm[nama_pk][kelas]  = detail

    # OWA per kelas
    skor_akhir = {}
    detail_owa = {}
    Q_func_ref = None
    for kelas in KELAS_LIST:
        scores_kelas = [skor_pakar[pk][kelas] for pk in EXPERTS]
        skor, owa_detail, Q_func, sorted_B = owa_aggregate(scores_kelas, r)
        skor_akhir[kelas] = skor
        detail_owa[kelas] = {
            'sorted_B': sorted_B,
            'steps':    owa_detail,
        }
        Q_func_ref = Q_func

    # Pilih kelas terbaik
    kelas_kmkk = max(skor_akhir, key=lambda k: SCALE_IDX[skor_akhir[k]])

    return {
        'kelas_kmkk':     kelas_kmkk,
        'skor_akhir':     skor_akhir,
        'skor_pakar':     skor_pakar,
        'detail_minimax': detail_mm,
        'detail_owa':     detail_owa,
        'Q_func':         Q_func_ref,
        'bobot_kriteria': BOBOT_KRITERIA,
        'umur_bucket':    _umur_bucket(int(user_data['umur'])),
        'r':              r,
        'q':              Q,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Makna Tidak Sehat — termasuk konteks penyakit
# ─────────────────────────────────────────────────────────────────────────────

# Pantangan makanan per kondisi penyakit
PANTANGAN_PENYAKIT = {
    'diabetes': {
        'label': 'Diabetes Melitus',
        'pantangan_menu': ['Nasi Putih', 'Jus Buah', 'Smoothie', 'Pisang'],
        'alasan': 'Indeks glikemik tinggi menyebabkan lonjakan gula darah drastis.',
        'risiko': [
            ('🩸 Hiperglikemia', 'Kadar gula darah melonjak setelah konsumsi karbohidrat sederhana berlebih — berisiko komplikasi neuropati dan retinopati.'),
            ('⚠️ Resistensi Insulin Parah', 'Sarapan tinggi gula memperparah resistensi insulin, mempercepat progresi diabetes tipe 2.'),
            ('💔 Risiko Kardiovaskular 2x Lipat', 'Penderita diabetes memiliki risiko penyakit jantung 2× lebih tinggi — pola makan buruk memperburuknya.'),
        ],
        'saran': [
            'Pilih nasi merah, nasi jagung, atau oatmeal sebagai pengganti nasi putih.',
            'Hindari minuman manis — pilih air putih atau teh hijau tanpa gula.',
            'Prioritaskan protein tinggi (telur, tahu, tempe) untuk memperlambat absorpsi glukosa.',
            'Konsumsi buah ber-indeks glikemik rendah: apel, jeruk — hindari pisang dan mangga.',
        ],
    },
    'hipertensi': {
        'label': 'Hipertensi (Tekanan Darah Tinggi)',
        'pantangan_menu': ['Daging Sapi', 'Omelette Sayur', 'Kopi Hitam'],
        'alasan': 'Tinggi lemak jenuh dan kafein dapat meningkatkan tekanan darah secara akut.',
        'risiko': [
            ('🫀 Risiko Stroke', 'Tekanan darah tidak terkontrol meningkatkan risiko stroke iskemik dan hemoragik secara signifikan.'),
            ('❤️ Kerusakan Pembuluh Darah', 'Tekanan tinggi kronis merusak dinding arteri, mempercepat aterosklerosis.'),
            ('🧠 Demensia Vaskular', 'Hipertensi jangka panjang berkaitan dengan penurunan fungsi kognitif dan demensia vaskular.'),
        ],
        'saran': [
            'Kurangi asupan natrium — hindari makanan olahan, asin, dan kecap berlebihan.',
            'Perbanyak kalium: bayam, pisang, alpukat membantu menurunkan tekanan darah.',
            'Hindari kopi/kafein saat sarapan — pilih teh hijau atau air putih.',
            'Prioritaskan ikan (omega-3) sebagai sumber protein — terbukti menurunkan tekanan darah.',
        ],
    },
    'kolesterol': {
        'label': 'Kolesterol Tinggi (Dislipidemia)',
        'pantangan_menu': ['Daging Sapi', 'Dada Ayam', 'Omelette Sayur', 'Telur Rebus'],
        'alasan': 'Tinggi lemak jenuh dan kolesterol dietary dapat meningkatkan LDL.',
        'risiko': [
            ('🩺 Aterosklerosis', 'LDL tinggi menumpuk di dinding arteri membentuk plak, mempersempit aliran darah.'),
            ('💔 Serangan Jantung', 'Kolesterol tidak terkontrol adalah faktor risiko utama infark miokard (serangan jantung).'),
            ('🧠 Stroke', 'Plak arteri karotis akibat kolesterol tinggi meningkatkan risiko stroke secara signifikan.'),
        ],
        'saran': [
            'Pilih protein nabati (tahu, tempe) atau ikan rendah lemak sebagai lauk utama.',
            'Perbanyak serat larut: oatmeal, brokoli, apel — menurunkan penyerapan kolesterol.',
            'Gunakan minyak zaitun atau hindari gorengan — pilih menu panggang/rebus.',
            'Alpukat mengandung lemak tak jenuh tunggal yang justru baik untuk profil lipid.',
        ],
    },
    'asam_urat': {
        'label': 'Asam Urat (Gout)',
        'pantangan_menu': ['Daging Sapi', 'Ikan Tuna', 'Ayam Panggang', 'Dada Ayam'],
        'alasan': 'Tinggi purin yang dapat meningkatkan kadar asam urat darah dan memicu serangan gout.',
        'risiko': [
            ('🦶 Serangan Gout Akut', 'Konsumsi purin tinggi memicu kristalisasi asam urat di sendi, menyebabkan nyeri hebat mendadak.'),
            ('🫘 Batu Ginjal', 'Hiperurisemia kronis meningkatkan risiko pembentukan batu ginjal urat.'),
            ('🩺 Kerusakan Ginjal', 'Asam urat tinggi jangka panjang dapat menyebabkan nefropati urat.'),
        ],
        'saran': [
            'Hindari daging merah dan makanan laut (seafood) tinggi purin.',
            'Pilih protein nabati: tahu dan tempe aman untuk penderita asam urat.',
            'Perbanyak minum air putih (min. 2L/hari) untuk membantu ekskresi asam urat.',
            'Konsumsi buah ceri, stroberi, dan blueberry — terbukti mengurangi serangan gout.',
        ],
    },
    'maag': {
        'label': 'Maag / Gastritis',
        'pantangan_menu': ['Kopi Hitam', 'Teh Hijau', 'Jeruk'],
        'alasan': 'Kafein dan asam sitrat dapat merangsang produksi asam lambung berlebih.',
        'risiko': [
            ('🔥 Iritasi Lambung', 'Makanan/minuman asam dan kafein memperparah peradangan dinding lambung.'),
            ('🤢 Mual dan Muntah', 'Lambung kosong di pagi hari sangat sensitif — melewatkan sarapan memperburuk gejala maag.'),
            ('⚠️ Ulkus Peptikum', 'Maag tidak tertangani dapat berkembang menjadi tukak lambung (ulkus peptikum).'),
        ],
        'saran': [
            'JANGAN skip sarapan — lambung kosong memperburuk maag secara signifikan.',
            'Pilih oatmeal sebagai karbohidrat — lembut di lambung dan membantu menetralkan asam.',
            'Hindari kopi dan teh saat perut kosong — pilih air putih atau susu rendah lemak.',
            'Makan dalam porsi kecil namun sering, kunyah perlahan.',
        ],
    },
    'anemia': {
        'label': 'Anemia (Kekurangan Zat Besi)',
        'pantangan_menu': ['Teh Hijau', 'Kopi Hitam'],
        'alasan': 'Tanin dalam teh dan kopi menghambat penyerapan zat besi secara signifikan.',
        'risiko': [
            ('😴 Kelelahan Kronis', 'Hemoglobin rendah menyebabkan suplai oksigen ke jaringan berkurang, memicu kelelahan terus-menerus.'),
            ('🧠 Gangguan Kognitif', 'Anemia pada anak dan remaja berdampak negatif pada konsentrasi dan prestasi belajar.'),
            ('❤️ Beban Jantung Meningkat', 'Jantung harus bekerja lebih keras mengkompensasi darah yang kurang oksigen.'),
        ],
        'saran': [
            'Pilih lauk kaya zat besi: daging sapi, ayam, ikan, telur, tempe.',
            'Konsumsi vitamin C bersamaan (jeruk, pepaya) untuk meningkatkan penyerapan zat besi.',
            'HINDARI teh dan kopi saat sarapan — minum setelah 1 jam makan.',
            'Bayam adalah pilihan sayur terbaik — kaya zat besi non-heme.',
        ],
    },
    'tidak_ada': {
        'label': 'Tidak Ada Penyakit Khusus',
        'pantangan_menu': [],
        'alasan': '',
        'risiko': [],
        'saran': ['Pertahankan pola makan seimbang dan bervariasi untuk menjaga kesehatan optimal.'],
    },
}


def get_makna_tidak_sehat(user_data: dict, kelas: str) -> dict:
    """
    Menghasilkan peringatan risiko kesehatan berdasarkan profil user,
    kondisi penyakit, dan konsekuensi sarapan tidak sehat.
    """
    risks     = []
    saran     = []
    umur      = int(user_data['umur'])
    kondisi   = user_data['kondisi_tubuh']
    aktivitas = user_data['aktivitas_harian']
    target    = user_data['target_kesehatan']
    penyakit  = user_data.get('kondisi_penyakit', 'tidak_ada')

    # --- Risiko berdasarkan penyakit ---
    info_penyakit = get_pantangan_penyakit(penyakit)
    for r in info_penyakit['risiko']:
        risks.append(r)
    for s in info_penyakit['saran']:
        saran.append(s)

    # --- Risiko berdasarkan kondisi tubuh ---
    if kondisi == 'gemuk':
        risks.append(('⚠️ Risiko Obesitas', 'Indeks massa tubuh berlebih meningkatkan risiko diabetes tipe 2, hipertensi, dan penyakit jantung koroner.'))
        risks.append(('⚠️ Resistensi Insulin', 'Sarapan tinggi gula sederhana memperburuk resistensi insulin pada kondisi tubuh gemuk.'))
        saran.append('Pilih sarapan rendah karbohidrat sederhana — hindari nasi putih berlebihan dan gorengan.')
        saran.append('Tingkatkan protein hewani/nabati untuk memperlambat penyerapan glukosa.')
    elif kondisi == 'kurus':
        risks.append(('⚠️ Risiko Malnutrisi', 'Berat badan kurang dapat mengindikasikan defisiensi kalori kronis yang melemahkan sistem imun.'))
        risks.append(('⚠️ Katabolisme Otot', 'Tanpa sarapan bergizi, tubuh akan memecah protein otot sebagai sumber energi.'))
        saran.append('Prioritaskan sarapan tinggi kalori + protein: telur, kacang-kacangan, susu full-cream.')
    elif kondisi == 'normal':
        risks.append(('ℹ️ Jaga Keseimbangan', 'Kondisi tubuh normal rentan bergeser jika pola makan tidak konsisten.'))

    # --- Risiko berdasarkan aktivitas ---
    if aktivitas == 'berat' and kondisi == 'kurus':
        risks.append(('🔴 Kritis: Energi Defisit', 'Aktivitas berat + tubuh kurus = risiko rhabdomyolysis dan penurunan performa ekstrem.'))
        saran.append('WAJIB sarapan tinggi karbohidrat kompleks + protein sebelum aktivitas berat.')
    if aktivitas == 'ringan' and kondisi == 'gemuk':
        risks.append(('⚠️ Penumpukan Lemak Viseral', 'Aktivitas ringan + kondisi gemuk = lemak menumpuk di organ dalam, meningkatkan risiko metabolik.'))

    # --- Risiko berdasarkan umur ---
    if umur > 50:
        risks.append(('⚠️ Risiko Osteoporosis', 'Di atas 50 tahun, kebutuhan kalsium dan vitamin D meningkat signifikan.'))
        risks.append(('⚠️ Metabolisme Melambat', 'Metabolisme basal menurun ~2% per dekade setelah usia 40. Porsi sarapan harus lebih presisi.'))
    elif umur < 18:
        risks.append(('ℹ️ Fase Pertumbuhan', 'Remaja butuh kalsium, zat besi, dan protein lebih tinggi. Melewatkan sarapan mengganggu konsentrasi belajar.'))

    # --- Risiko mismatch target vs kondisi ---
    if target == 'energi' and kondisi == 'gemuk':
        risks.append(('⚠️ Target Tidak Selaras', 'Target energi tinggi tidak ideal untuk kondisi tubuh gemuk — risiko penumpukan kalori berlebih.'))
    if target == 'diet' and kondisi == 'kurus':
        risks.append(('⚠️ Target Berbahaya', 'Target diet pada kondisi tubuh kurus berisiko menyebabkan eating disorder dan malnutrisi berat.'))

    # --- Dampak umum skip/sarapan tidak sehat ---
    dampak_skip = [
        ('🧠 Penurunan Fungsi Kognitif', 'Glukosa darah rendah di pagi hari menghambat fungsi prefrontal cortex — konsentrasi dan memori kerja terganggu.'),
        ('🏋️ Penurunan Performa Fisik', 'Glikogen otot tidak terisi optimal menyebabkan kelelahan lebih cepat dan risiko cedera meningkat.'),
        ('🍽️ Overeating Siang/Malam', 'Melewatkan sarapan memicu lonjakan ghrelin (hormon lapar) yang menyebabkan makan berlebihan.'),
        ('⚡ Hipoglikemia', 'Gula darah terlalu rendah menyebabkan pusing, gemetar, keringat dingin, dan pingsan pada kasus ekstrem.'),
        ('🔥 Metabolisme Melambat', 'Tubuh masuk "starvation mode" — membakar kalori lebih sedikit dan menyimpan lebih banyak sebagai lemak.'),
        ('💔 Risiko Kardiovaskular', 'Studi menunjukkan melewatkan sarapan rutin berkaitan dengan peningkatan risiko penyakit jantung dan stroke.'),
    ]

    return {
        'risks':          risks,
        'saran':          saran,
        'dampak_skip':    dampak_skip,
        'kelas':          kelas,
        'penyakit_info':  info_penyakit,
        'penyakit_key':   penyakit,
    }


def get_pantangan_penyakit(penyakit: str) -> dict:
    """Return info pantangan untuk digunakan di filter menu (supports comma-separated multiple)."""
    if not penyakit or penyakit == 'tidak_ada':
        return PANTANGAN_PENYAKIT['tidak_ada']
        
    parts = [p.strip() for p in penyakit.split(',') if p.strip()]
    if len(parts) == 1:
        return PANTANGAN_PENYAKIT.get(parts[0], PANTANGAN_PENYAKIT['tidak_ada'])
        
    merged = {
        'label': 'Komplikasi Penyakit (' + ', '.join([PANTANGAN_PENYAKIT.get(p, {}).get('label', p) for p in parts]) + ')',
        'pantangan_menu': [],
        'alasan': 'Kombinasi kondisi penyakit Anda.',
        'risiko': [],
        'saran': []
    }
    
    seen_menus = set()
    for p in parts:
        info = PANTANGAN_PENYAKIT.get(p)
        if info:
            for menu in info.get('pantangan_menu', []):
                if menu not in seen_menus:
                    seen_menus.add(menu)
                    merged['pantangan_menu'].append(menu)
            merged['risiko'].extend(info.get('risiko', []))
            merged['saran'].extend(info.get('saran', []))
            
    return merged      