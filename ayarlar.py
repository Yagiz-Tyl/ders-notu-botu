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

# BotFather'dan alınan gizli anahtar. Boşsa bot.py uyarı verip durur.
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()

# Yeni kullanıcıya bir kez verilen ücretsiz kredi.
# .env'den gelen her değer metindir, bu yüzden int() ile sayıya çeviriyoruz.
BASLANGIC_KREDISI = int(os.getenv("BASLANGIC_KREDISI", "5"))

# /gizlilik metninde görünen, verisini sildirmek isteyenlerin yazacağı adres.
ILETISIM = os.getenv("ILETISIM", "").strip()

# Kullanıcıların ve kredilerin tutulduğu SQLite dosyası.
VERITABANI_YOLU = PROJE_KLASORU / "bot.db"
