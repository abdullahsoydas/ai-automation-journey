import json
import os
import sys
import requests
import datetime
from dotenv import load_dotenv
from groq import Groq
from typing import Literal, Optional
from pydantic import BaseModel, ValidationError

def kurlari_cek():
    try:
        yanit = requests.get("https://open.er-api.com/v6/latest/USD", timeout=10)
        yanit.raise_for_status()
        veri = yanit.json()

        usd_try_kuru = veri["rates"]["TRY"]
        usd_eur_kuru = veri["rates"]["EUR"]
    except requests.exceptions.Timeout:
        print("Hata: Sunucu 10 saniye içinde yanit vermedi.")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        print("Bağlanti veya API hatasi:", e)
        sys.exit(1)
    except KeyError as e:
        print("API yanitinda beklenen alan bulunamadi:", e)
        sys.exit(1)

    eur_try_kuru = usd_try_kuru / usd_eur_kuru
    return {
        "TRY": 1.0,
        "USD": usd_try_kuru,
        "EUR": eur_try_kuru,
    }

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

class TalepAnalizi(BaseModel):
    kategori: Literal["FATURA", "DESTEK", "SIPARIS", "DIGER"]
    gonderici: Optional[str] = None
    tutar: Optional[float] = None
    para_birimi: Optional[Literal["TRY", "USD", "EUR"]] = None
    aciliyet: Literal["YUKSEK", "ORTA", "DUSUK"]
    kisa_ozet: str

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
        veri = json.loads(ham_cevap)
        dogrulanmis = TalepAnalizi(**veri)
        return dogrulanmis.model_dump()
    except json.JSONDecodeError as e:
        print("Hata: Model gecerli JSON dondurmedi:", e)
        return None
    except ValidationError as e:
        print("Hata: Pydantic dogrulama hatasi:", e)
        return None
    except Exception as e:
        print("Hata: Groq API cagrisi basarisiz:", e)
        return None

def rapor_olustur(talepler, kurlar):
    kategori_dagilimi = {}
    toplam_fatura_try = 0.0
    acil_talepler = []

    for talep in talepler:
        kategori = talep["kategori"]
        kategori_dagilimi[kategori] = kategori_dagilimi.get(kategori, 0) + 1

        if kategori == "FATURA" and talep["tutar"] is not None:
            para_birimi = talep["para_birimi"]
            if para_birimi in kurlar:
                tutar_try = round(talep["tutar"] * kurlar[para_birimi], 2)
                talep["tutar_try"] = tutar_try
                toplam_fatura_try += tutar_try

        if talep["aciliyet"] == "YUKSEK":
            acil_talepler.append(talep)

    return {
        "olusturulma_zamani": datetime.datetime.now().isoformat(),
        "toplam_islenen_mail": len(talepler),
        "kategori_dagilimi": kategori_dagilimi,
        "toplam_fatura_try": round(toplam_fatura_try, 2),
        "acil_talep_sayisi": len(acil_talepler),
        "acil_talepler": acil_talepler,
        "tum_talepler": talepler,
    }

def webhook_gonder(webhook_url, paket):
    try:
        yanit = requests.post(webhook_url, json=paket, timeout=10)
        yanit.raise_for_status()
        print("Webhook gonderildi, durum kodu:", yanit.status_code)
    except requests.exceptions.Timeout:
        print("Hata: Sunucu 10 saniye içinde yanit vermedi.")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        print("Bağlanti veya API hatasi:", e)
        sys.exit(1)

load_dotenv()
api_key = os.getenv("GROQ_API_KEY")
webhook_url = os.getenv("WEBHOOK_URL")

if not api_key:
    print("Hata: GROQ_API_KEY .env dosyasinda bulunamadi!")
    sys.exit(1)
if not webhook_url:
    print("Hata: WEBHOOK_URL .env dosyasinda bulunamadi!")
    sys.exit(1)

client = Groq(api_key=api_key)

try:
    with open("ham_mailler.txt", "r", encoding="utf-8") as dosya:
        icerik = dosya.read()
except FileNotFoundError:
    print("Hata: ham_mailler.txt dosyasi bulunamadi!")
    sys.exit(1)

parcalar = [parca.strip() for parca in icerik.split("---") if parca.strip()]

kurlar = kurlari_cek()

sonuclar = []
for sira, parca in enumerate(parcalar, start=1):
    print(f"{sira}. e-posta analiz ediliyor...")
    analiz = mail_analiz_et(client, parca)
    if analiz:
        sonuclar.append(analiz)

rapor = rapor_olustur(talepler=sonuclar, kurlar=kurlar)

with open("gun6_rapor.json", "w", encoding="utf-8") as cikti:
    json.dump(rapor, cikti, ensure_ascii=False, indent=2)

webhook_gonder(webhook_url=webhook_url, paket=rapor)