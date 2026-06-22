from app import app, db, MenuNasi, MenuLauk, MenuSayur, MenuBuah, MenuMinuman

with app.app_context():
    print("--- NASI ---")
    for m in MenuNasi.query.all():
        print(m.id, m.nama, m.kalori, m.protein, m.lemak, m.karbohidrat, m.serat, m.vitamin, m.vegetarian, m.tag_penyakit)
    print("--- LAUK ---")
    for m in MenuLauk.query.all()[:5]:
        print(m.id, m.nama)
    print("--- SAYUR ---")
    for m in MenuSayur.query.all()[:5]:
        print(m.id, m.nama)
    print("--- BUAH ---")
    for m in MenuBuah.query.all()[:5]:
        print(m.id, m.nama)
    print("--- MINUMAN ---")
    for m in MenuMinuman.query.all()[:5]:
        print(m.id, m.nama)
