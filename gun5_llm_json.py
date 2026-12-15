import json
import os
import sys
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    print("Hata: GROQ_API_KEY .env dosyasinda bulunamadi!")
    sys.exit(1)

client = Groq(api_key=api_key)

SYSTEM_PROMPT = """Sen bir kurumsal e-posta analiz asistanisin.
Sana verilen e-postayi oku ve YALNIZCA asagidaki 6 anahtardan olusan gecerli bir JSON nesnesi dondur.

Kurallar:
- Yalnizca gonderici, tutar ve para_birimi alanlari metinde yoksa null olabilir; bunlar icin asla tahmin yurutme.
- kategori, aciliyet ve kisa_ozet alanlari ASLA null olamaz, her zaman doldurulmalidir.

Anahtarlar:
- kategori: Sadece "FATURA", "DESTEK", "SIPARIS" veya "DIGER"
- gonderici: Gonderenin adi soyadi (sadece adi geciyorsa onu yaz, hic isim yoksa null)
- tutar: Sadece sayisal deger, ornegin 14500 veya 850 (tutar yoksa null)
- para_birimi: "TRY", "USD" veya "EUR" (tutar yoksa null)
- aciliyet: "YUKSEK" (acil/engelleyici sorun veya yakin son odeme tarihi), "ORTA" (standart fatura/siparis talebi) veya "DUSUK" (bilgilendirme/toplanti notu)
- kisa_ozet: Talebi aciklayan tek cumlelik net ozet
"""


def mail_analiz_et(client, metin):
    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": metin},
            ],
        )
        ham_cevap = response.choices[0].message.content
        return json.loads(ham_cevap)
    except json.JSONDecodeError as e:
        print("Hata: Model gecerli JSON dondurmedi:", e)
        return None
    except Exception as e:
        print("Hata: Groq API cagrisi basarisiz:", e)
        return None


try:
    with open("ham_mailler.txt", "r", encoding="utf-8") as dosya:
        icerik = dosya.read()
except FileNotFoundError:
    print("Hata: ham_mailler.txt dosyasi bulunamadi!")
    sys.exit(1)

parcalar = [parca.strip() for parca in icerik.split("---") if parca.strip()]

sonuclar = []
for sira, parca in enumerate(parcalar, start=1):
    print(f"{sira}. e-posta analiz ediliyor...")
    analiz = mail_analiz_et(client, parca)
    if analiz:
        sonuclar.append(analiz)

with open("yapilandirilmis_talepler.json", "w", encoding="utf-8") as cikti:
    json.dump(sonuclar, cikti, ensure_ascii=False, indent=2)

print(f"Tamamlandi! Toplam {len(sonuclar)} e-posta yapilandirilmis_talepler.json dosyasina kaydedildi.")