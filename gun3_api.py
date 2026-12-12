import json
import requests
import sys

try:
    with open("ozet.json", "r", encoding="utf-8") as dosya:
        ozet_verisi = json.load(dosya)
        fatura_toplami_tl = ozet_verisi["fatura_toplami"]
except FileNotFoundError:
    print("Hata: ozet.json dosyasi bulunamadi!")
    sys.exit(1)
except KeyError as e:
    print("ozet.json icinde beklenen alan bulunamadi:", e)
    sys.exit(1)

try:
    yanit = requests.get("https://open.er-api.com/v6/latest/USD", timeout=10)
    yanit.raise_for_status()
    veri = yanit.json()

    usd_try_kuru = veri["rates"]["TRY"]
    usd_eur_kuru = veri["rates"]["EUR"]
    guncelleme_tarihi = veri["time_last_update_utc"]
except requests.exceptions.Timeout:
    print("Hata: Sunucu 10 saniye içinde yanit vermedi.")
    sys.exit(1)
except requests.exceptions.RequestException as e:
    print("Bağlanti veya API hatasi:", e)
    sys.exit(1)
except KeyError as e:
    print("API yanitinda beklenen alan bulunamadi:", e)
    sys.exit(1)


fatura_toplami_usd = round(fatura_toplami_tl / usd_try_kuru, 2)
fatura_toplami_eur = round(fatura_toplami_usd * usd_eur_kuru, 2)

sonuc = {    
    "guncelleme_tarihi": guncelleme_tarihi,
    "usd_try_kuru": usd_try_kuru,
    "fatura_toplami_tl": fatura_toplami_tl,
    "fatura_toplami_usd": fatura_toplami_usd,
    "fatura_toplami_eur": fatura_toplami_eur
}

with open("kur_raporu.json", "w", encoding="utf-8") as cikti:
    json.dump(sonuc, cikti, ensure_ascii=False, indent=2)

print("Islem tamamlandi:", sonuc)