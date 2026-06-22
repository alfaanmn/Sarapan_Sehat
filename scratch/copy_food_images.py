import shutil
import os

brain_dir = r"C:\Users\GABAN\.gemini\antigravity-ide\brain\06231c7f-0b67-4d5c-88b8-dd78020289bd"
dest_dir = r"c:\KULIAH\KULIAH SEMESTER 6\TEORI\spk\SPK_SARAPAN_SEHAT_v2\SPK_SARAPAN_SEHAT\static\images"

files_to_copy = {
    "food_bubur_ayam_1782015124350.png": "food_bubur_ayam.png",
    "food_oatmeal_1782015141783.png": "food_oatmeal.png",
    "food_omelet_1782015156562.png": "food_omelet.png",
    "food_pancake_1782015171490.png": "food_pancake.png",
    "food_green_smoothie_1782015187027.png": "food_green_smoothie.png",
    "food_nasi_goreng_1782015202473.png": "food_nasi_goreng.png",
}

for src_name, dest_name in files_to_copy.items():
    src_path = os.path.join(brain_dir, src_name)
    dest_path = os.path.join(dest_dir, dest_name)
    if os.path.exists(src_path):
        shutil.copy2(src_path, dest_path)
        print(f"Copied {src_name} to {dest_name}")
    else:
        print(f"Source not found: {src_path}")
