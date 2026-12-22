"""Botun bütün ayarları burada, .env dosyasından okunur.

Kodun başka hiçbir yerinde gizli anahtar ya da sabit sınır yazmıyoruz.
Böylece bir değeri değiştirmek için sadece .env dosyasına bakmak yeterli.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Bu dosyanın bulunduğu klasör, yani projenin ana klasörü.
PROJE_KLASORU = Path(__file__).parent

# .env dosyasındaki satırları ortam değişkenlerine yükler.
load_dotenv(PROJE_KLASORU / ".env")


def metin_oku(ad, varsayilan=""):
    """.env'den bir metin okur. Satır yoksa ya da boşsa varsayılanı döner."""
    return os.getenv(ad, "").strip() or varsayilan


def sayi_oku(ad, varsayilan):
    """.env'den gelen her değer metindir, int() ile sayıya çeviriyoruz."""
    return int(metin_oku(ad, str(varsayilan)))


# --- Gizli anahtarlar ---
# BotFather'dan alınan gizli anahtar. Boşsa bot.py uyarı verip durur.
BOT_TOKEN = metin_oku("BOT_TOKEN")
# OpenAI anahtarı. Boşsa bot çalışır ama /ozet kapalı olur.
OPENAI_API_KEY = metin_oku("OPENAI_API_KEY")

# --- Genel ---
# /gizlilik metninde görünen, kullanıcıların sana ulaşacağı adres.
ILETISIM = metin_oku("ILETISIM")
# Yeni kullanıcıya bir kez verilen ücretsiz kredi.
BASLANGIC_KREDISI = sayi_oku("BASLANGIC_KREDISI", 5)
# Kullanıcıların ve kredilerin tutulduğu SQLite dosyası.
VERITABANI_YOLU = PROJE_KLASORU / "bot.db"

# --- Yapay zekâ ---
MODEL = metin_oku("MODEL", "gpt-6-luna")
# Modelin 1 milyon token için dolar fiyatı. Sadece Terminal'deki maliyet tahmini için.
GIRDI_FIYATI = 0.10
CIKTI_FIYATI = 0.50

# --- Not sınırları ---
MIN_KARAKTER = 200
MAKS_KARAKTER = sayi_oku("MAKS_KARAKTER", 60_000)
MAKS_DOSYA_MB = sayi_oku("MAKS_DOSYA_MB", 5)
MAKS_SAYFA = 200
# Bundan uzun notlar bu boyda parçalara bölünür.
PARCA_KARAKTER = 12_000

# --- Kötüye kullanım sınırları ---
KISI_GUNLUK_SINIR = sayi_oku("KISI_GUNLUK_SINIR", 10)
BOT_GUNLUK_SINIR = sayi_oku("BOT_GUNLUK_SINIR", 100)
DAKIKALIK_MESAJ_SINIRI = 40

# --- Süreler (saniye) ---
# Bir PDF'i okumak bundan uzun sürerse vazgeçeriz.
PDF_SURESI = 30
# Uzun not art arda birkaç mesajla gelir. Son mesajdan sonra bu kadar bekleriz.
PARCA_BEKLEME = 1.5
# "Özetle" düğmesine basılmazsa not bu süre sonunda bellekten silinir.
NOT_OMRU = 15 * 60
