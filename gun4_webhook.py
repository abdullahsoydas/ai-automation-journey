import json
import datetime
import requests
import sys
import os
from dotenv import load_dotenv

load_dotenv()
webhook_url = os.getenv("WEBHOOK_URL")

if not webhook_url:
    print("Hata: WEBHOOK_URL .env dosyasinda bulunamadi!")
    sys.exit(1)

try:
    with open("kur_raporu.json", "r", encoding="utf-8") as dosya:
        kur_raporu_verisi = json.load(dosya)
    fatura_toplami_tl = kur_raporu_verisi["fatura_toplami_tl"]
    guncelleme_tarihi = kur_raporu_verisi["guncelleme_tarihi"]
    usd_try_kuru = kur_raporu_verisi["usd_try_kuru"]
    fatura_toplami_usd = kur_raporu_verisi["fatura_toplami_usd"]
    fatura_toplami_eur = kur_raporu_verisi["fatura_toplami_eur"]
except FileNotFoundError:
    print("Hata: kur_raporu.json dosyasi bulunamadi!")
    sys.exit(1)
except KeyError as e:
    print("kur_raporu.json icinde beklenen alan bulunamadi:", e)
    sys.exit(1)

if fatura_toplami_tl > 10000:
    oncelik = "YUKSEK"
    mesaj = "Yuksek tutarli fatura ozeti onay bekliyor."
else:
    oncelik = "NORMAL"
    mesaj = "Gunluk fatura ozeti hazir."

gonderim_zamani = datetime.datetime.now().isoformat()

paket ={
    **kur_raporu_verisi,
    "oncelik" : oncelik,
    "mesaj" : mesaj,
    "gonderim_zamani" : gonderim_zamani
}

headers = {
    "X-Kaynak-Sistem": "BST-Otomasyon-Botu",
    "X-Gizli-Anahtar": "test-token-123"
}

try:
    yanit = requests.post(webhook_url, json=paket, headers=headers, timeout=10)
    yanit.raise_for_status()
except requests.exceptions.Timeout:
    print("Hata: Sunucu 10 saniye içinde yanit vermedi.")
    sys.exit(1)
except requests.exceptions.RequestException as e:
    print("Bağlanti veya API hatasi:", e)
    sys.exit(1)

print(yanit.status_code)