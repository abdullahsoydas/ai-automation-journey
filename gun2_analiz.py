import json

with open("talepler.txt", "r", encoding="utf-8") as dosya:
    satirlar = dosya.readlines()

fatura_detaylar = []
kategori_sayilari = {}
toplam_tutar = 0

for i in satirlar:
    if not i.strip():
        continue
    parcalar = i.strip().split("|")
    kategori = parcalar[0].strip()

    if kategori == "FATURA":
        fatura_detaylar.append(parcalar[2].strip())
    kategori_sayilari[kategori] = kategori_sayilari.get(kategori, 0) + 1

for tutar in fatura_detaylar:
    toplam_tutar += int(tutar.replace("TL", "").strip())

sonuc = {
    "toplam_talep": sum(kategori_sayilari.values()),
    "kategori_sayilari": kategori_sayilari,
    "fatura_toplami": toplam_tutar,
}

with open("ozet.json", "w", encoding="utf-8") as cikti:
    json.dump(sonuc, cikti, ensure_ascii=False, indent=2)

print("Analiz tamamlandi:", sonuc)