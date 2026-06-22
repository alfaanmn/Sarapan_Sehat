import os
from groq import Groq
from dotenv import load_dotenv

# Load .env variables
load_dotenv()

def get_groq_client():
    # Reload .env dynamically so key changes are picked up without restarting server
    load_dotenv(override=True)
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or api_key == "YOUR_GROQ_API_KEY":
        return None
    try:
        return Groq(api_key=api_key)
    except Exception as e:
        print(f"[GROQ INIT ERROR] {e}")
        return None

def tanya_chatbot(pesan_user, history=None):
    """
    Mengirimkan pesan ke Groq API LLaMA3 untuk konsultasi gizi.
    Mendukung riwayat percakapan.
    """
    client = get_groq_client()
    if not client:
        import random
        mock_replies = [
            "Sebagai konsultan gizi SPK Sarapan Sehat, saya sangat menyarankan menu dengan serat tinggi seperti oatmeal dan pisang untuk menjaga gula darah stabil.",
            "Bagi penderita diabetes, batasi asupan karbohidrat sederhana. Pilihlah roti gandum atau nasi merah dipadu telur rebus.",
            "Menu sarapan ideal terdiri dari karbohidrat kompleks, protein (seperti telur/tempe), sedikit lemak sehat, dan serat dari buah/sayur.",
            "Untuk meningkatkan energi sebelum berolahraga, Anda bisa mengonsumsi buah apel atau pisang sekitar 30 menit sebelum memulai aktivitas.",
            "Ada yang ingin Anda tanyakan mengenai kandungan nutrisi menu sarapan Anda?"
        ]
        return "[Mode Simulasi] " + random.choice(mock_replies)

    if history is None:
        history = []

    # Prompt sistem agar chatbot bersikap profesional sebagai konsultan gizi sarapan sehat
    system_prompt = (
        "Anda adalah Ahli Gizi AI profesional untuk aplikasi 'SPK Sarapan Sehat'.\n"
        "Tugas Anda:\n"
        "- Memberikan saran gizi, tips diet, dan rekomendasi menu sarapan sehat.\n"
        "- Menjawab pertanyaan seputar nutrisi bahan makanan (kalori, protein, dll.) dengan akurat.\n"
        "- Menjelaskan apakah suatu makanan cocok untuk kondisi penyakit tertentu (seperti diabetes atau hipertensi).\n"
        "- Berbicara dengan bahasa Indonesia yang santun, ramah, edukatif, dan mudah dipahami.\n"
        "- Berikan jawaban yang ringkas namun informatif (maksimal 2-3 paragraf).\n\n"
        "PENTING: Jika Anda merekomendasikan menu makanan spesifik yang ada dalam daftar menu kami di bawah ini, silakan tulis di baris paling terakhir dari respon Anda dengan format persis:\n"
        "RECOMMENDED_MENUS: [MenuA, MenuB, ...]\n\n"
        "Daftar menu kami yang valid:\n"
        "- Nasi: Nasi Putih, Nasi Merah, Nasi Jagung, Nasi Shirataki, Oatmeal\n"
        "- Lauk: Telur Rebus, Ayam Panggang, Ikan Tuna, Tempe, Tahu, Dada Ayam, Daging Sapi, Omelette Sayur\n"
        "- Sayur: Brokoli, Bayam, Wortel, Selada, Tumis Kangkung\n"
        "- Buah: Pisang, Apel, Pepaya, Jeruk, Alpukat\n"
        "- Minuman: Air Putih, Susu Rendah Lemak, Susu Protein, Jus Buah, Smoothie, Teh Hijau, Kopi Hitam"
    )

    # Susun pesan untuk API
    messages = [{"role": "system", "content": system_prompt}]
    
    # Tambahkan history jika ada
    for h in history:
        messages.append({"role": "user", "content": h.get("user", "")})
        messages.append({"role": "assistant", "content": h.get("bot", "")})

    # Tambahkan pesan saat ini
    messages.append({"role": "user", "content": pesan_user})

    try:
        completion = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=messages,
            temperature=0.7,
            max_tokens=1024,
            top_p=1,
            stream=False,
        )
        
        if completion and completion.choices:
            return completion.choices[0].message.content.strip()
        else:
            return "Error: Tidak ada respon dari Chatbot Groq."

    except Exception as e:
        return f"Error: {e}"


def get_custom_disease_restrictions(disease_name):
    """
    Mengambil data pantangan makanan, risiko, dan saran untuk penyakit kustom menggunakan AI.
    Mendukung Groq Llama dan Gemini Flash.
    """
    import json
    
    prompt = f"""
Anda adalah sistem analisis medis dan gizi untuk aplikasi SPK Sarapan Sehat.
Analisis kondisi penyakit/medis berikut: "{disease_name}"

Tugas Anda:
1. Tentukan makanan apa saja dari daftar menu kami yang TIDAK BOLEH atau SEBAIKNYA DIHINDARI oleh penderita penyakit tersebut.
Daftar menu kami adalah:
- Nasi Putih, Nasi Merah, Nasi Jagung, Nasi Shirataki, Oatmeal
- Telur Rebus, Ayam Panggang, Ikan Tuna, Tempe, Tahu, Dada Ayam, Daging Sapi, Omelette Sayur
- Brokoli, Bayam, Wortel, Selada, Tumis Kangkung
- Pisang, Apel, Pepaya, Jeruk, Alpukat
- Air Putih, Susu Rendah Lemak, Susu Protein, Jus Buah, Smoothie, Teh Hijau, Kopi Hitam

2. Berikan alasan medis singkat mengapa makanan tersebut harus dihindari.
3. Berikan 3 risiko kesehatan spesifik jika tetap mengonsumsi sarapan yang tidak sesuai.
4. Berikan 3-4 saran pola makan sarapan yang baik untuk kondisi ini.

Format output wajib berupa JSON yang valid dengan skema berikut:
{{
    "label": "Nama Penyakit Resmi (contoh: Gagal Ginjal Kronis)",
    "pantangan_menu": ["Nama Menu 1", "Nama Menu 2"], // Harus persis sama dengan nama di daftar menu kami di atas! Kosongkan jika tidak ada pantangan dari menu kami.
    "alasan": "Alasan medis singkat...",
    "risiko": [
        ["Ikon & Nama Risiko 1", "Penjelasan risiko 1..."],
        ["Ikon & Nama Risiko 2", "Penjelasan risiko 2..."],
        ["Ikon & Nama Risiko 3", "Penjelasan risiko 3..."]
    ],
    "saran": [
        "Saran 1...",
        "Saran 2...",
        "Saran 3...",
        "Saran 4..."
    ]
}}
Kembalikan HANYA JSON tanpa format markdown (seperti ```json ... ```) atau penjelasan tambahan.
"""

    # 1. Coba pakai Groq
    client = get_groq_client()
    if client:
        try:
            completion = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=1024,
                response_format={"type": "json_object"}
            )
            if completion and completion.choices:
                res_text = completion.choices[0].message.content.strip()
                # Parse to ensure it is valid JSON
                return json.loads(res_text)
        except Exception as e:
            print(f"[GROQ CUSTOM DISEASE ERROR] {e}")

    # 2. Fallback ke Gemini
    try:
        from models.vision_service import get_gemini_client
        gemini_client = get_gemini_client()
        if gemini_client:
            from google.genai import types
            response = gemini_client.models.generate_content(
                model="gemini-2.5-flash",
                contents=[prompt],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.3
                )
            )
            if response and response.text:
                return json.loads(response.text.strip())
    except Exception as e:
        print(f"[GEMINI CUSTOM DISEASE ERROR] {e}")

    # 3. Fallback jika kedua API gagal (Mock data)
    return {
        "label": disease_name.title(),
        "pantangan_menu": ["Kopi Hitam", "Daging Sapi"],
        "alasan": "Kondisi tubuh memerlukan batasan makanan tinggi kafein dan lemak jenuh jenuh.",
        "risiko": [
            ["⚠️ Peningkatan Gejala", "Konsumsi makanan tidak sesuai memperparah gejala akut."],
            ["🤢 Gangguan Pencernaan", "Beban kerja organ pencernaan meningkat akibat makanan berat."],
            ["📉 Penurunan Energi", "Ketidakseimbangan nutrisi memicu kelelahan lebih awal."]
        ],
        "saran": [
            "Pilih makanan bertekstur lembut dan mudah dicerna.",
            "Utamakan hidrasi dengan air putih yang cukup.",
            "Hindari makanan berkafein tinggi di pagi hari.",
            "Konsumsi porsi kecil namun terjadwal."
        ]
    }
