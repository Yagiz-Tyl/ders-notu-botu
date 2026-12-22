# Ders Notu Botu

Ders notlarını Türkçe maddeler halinde özetleyen, kredili Telegram botu.

**Durum:** 1. adım (`/start`, `/kredi`, `/gizlilik`, veritabanı). Sırada: metin özeti, sonra PDF ve .txt.

## 1. BotFather'dan token al

1. Telegram'da mavi onay işaretli **@BotFather** hesabını aç, `/newbot` yaz.
2. Botun görünen adını yaz, örneğin `Ders Notu Özeti`.
3. Kullanıcı adını yaz. Benzersiz olmalı ve `bot` ile bitmeli, örneğin `ornek_ders_notu_bot`.
4. BotFather sana uzun bir token verir. Bu token botun şifresidir, kimseyle paylaşma.
   Yanlışlıkla paylaşırsan BotFather'a `/revoke` yazıp yenisini al.

## 2. Kurulum (Mac, Terminal)

Python 3.11 ile 3.15 arası bir sürüm gerekir. Kontrol: `python3 --version`.
Daha eskiyse https://www.python.org/downloads/ adresinden kur ve yeni bir Terminal aç.

Proje klasörünün içindeyken:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp -n .env.example .env
chmod 600 .env
open -e .env
```

Açılan dosyada `BOT_TOKEN=` satırının sonuna token'ı yapıştır. `ILETISIM=` satırına kullanıcıların
sana ulaşacağı adresi yaz (herkese görünür), sonra kaydet.

## 3. Çalıştır

```bash
source .venv/bin/activate
python bot.py
```

Bot, Terminal açık kaldığı sürece çalışır. Durdurmak için `Ctrl+C`.

## Testler

```bash
python -m unittest discover testler
```

## Saklanan veri

`bot.db` içinde yalnızca Telegram kullanıcı kimliği ve kalan kredi tutulur.
Mac diskinin şifreli olması için Sistem Ayarları > Gizlilik ve Güvenlik > FileVault açık olmalı.

Silinmek isteyen kullanıcı için (12345 yerine onun kimliği):

```bash
sqlite3 bot.db "DELETE FROM kullanicilar WHERE kullanici_id = 12345;"
```

## Lisans

Tüm hakları saklıdır. Kod yalnızca incelenmek üzere herkese açıktır; izinsiz kopyalanamaz,
dağıtılamaz veya kullanılamaz. Ayrıntılar: [LICENSE](LICENSE).
