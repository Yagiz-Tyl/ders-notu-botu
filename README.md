# Ders Notu Botu

Ders notlarını Türkçe maddeler halinde özetleyen, kredili Telegram botu.

> **English:** A Telegram bot that turns lecture notes (text, PDF or .txt) into short Turkish summaries with three study questions, using a simple credit system. Written in Python with aiogram and the OpenAI API.

1. Öğrenci notunu bota gönderir.
2. Bot notu yapay zekâya (OpenAI) özetletir.
3. Öğrenci özeti ve notla ilgili 3 çalışma sorusunu alır.

Python ve aiogram ile yazıldı. Geliştirme aşamasında, henüz herkese açık bir bot adresi yok.

## Komutlar

| Komut | Ne yapar |
|---|---|
| `/start` | Karşılar, ilk gelişte ücretsiz kredi verir |
| `/ozet` | Yapıştırılan metni, PDF'i veya .txt dosyasını özetler (1 kredi) |
| `/kredi` | Kalan krediyi gösterir |
| `/iptal` | Gönderilen notu siler |
| `/gizlilik` | Hangi verinin neden kullanıldığını anlatır |
| `/sil` | Kullanıcının kaydını siler |

## Kurulum (Mac)

<details>
<summary>Adımları göster</summary>

**1. Telegram token'ı.** Telegram'da mavi onaylı **@BotFather** hesabına `/newbot` yaz. Bir ad,
sonra `bot` ile biten bir kullanıcı adı ver (örnek: `ornek_ders_notu_bot`). Sana verdiği uzun
token botun şifresidir.

**2. OpenAI anahtarı.** https://platform.openai.com adresinde hesap aç, en az 5 $ yükle ve bir API
anahtarı oluştur. Otomatik yükleme (auto recharge) kapalı kalsın; böylece yüklediğinden fazlası
harcanmaz. Bu adımı atlarsan bot yine açılır, sadece `/ozet` çalışmaz.

**3. Çalıştır.** Terminal'de proje klasörüne girip şunu yaz:

```bash
bash baslat.sh
```

İlk seferde `.env` dosyası açılır. `BOT_TOKEN=`, `OPENAI_API_KEY=` ve `ILETISIM=` satırlarını
doldur, kaydet ve aynı komutu tekrar çalıştır. Durdurmak için `Ctrl+C`.

Token'ı ve anahtarı kimseyle paylaşma. Sızarsa token için BotFather'da `/revoke`, anahtar için
OpenAI panelinden silme yolunu kullan ve yenisini al.

Mac diskinin şifreli olması için Sistem Ayarları > Gizlilik ve Güvenlik > FileVault açık olmalı.

</details>

<details>
<summary>Bir şey çalışmazsa</summary>

Bot, sorunun türünü Terminal'e yazar:

| Terminal'deki yazı | Anlamı |
|---|---|
| `Token geçersiz` | `.env` içindeki `BOT_TOKEN` yanlış |
| `AuthenticationError` | `OPENAI_API_KEY` yanlış |
| `RateLimitError` | OpenAI bakiyen bitmiş ya da çok hızlı istek gitmiş |
| `APIConnectionError` | İnternet bağlantısı sorunu |

Deneme sırasında kredin biterse `/sil`, sonra `/start` yazıp yeni kredi alabilirsin.

</details>

## Neyin nerede olduğu

| Dosya | Görevi |
|---|---|
| `bot.py` | Botu başlatır |
| `ayarlar.py` | `.env` dosyasını ve bütün sınırları okur |
| `veritabani.py` | Kullanıcı kimliği ve kredi (SQLite) |
| `komutlar/genel.py` | `/start`, `/kredi`, `/gizlilik`, `/sil` |
| `komutlar/ozet.py` | `/ozet` akışı |
| `ozetleyici.py` | Metni böler, OpenAI'a gönderir |
| `dosya_okuyucu.py`, `pdf_ayikla.py` | PDF ve .txt'den metin çıkarır |
| `sinirlar.py` | Günlük özet ve hız sınırları |
| `testler/` | Otomatik testler: `.venv/bin/python -m unittest discover testler` |

## Gizlilik

Yalnızca Telegram kullanıcı kimliği ve kalan kredi saklanır. Notlar diske yazılmaz, özetlenmesi
için OpenAI'a gönderilir.

## Lisans

Tüm hakları saklıdır, izinsiz kullanılamaz. Ayrıntılar: [LICENSE](LICENSE).

İletişim: yagizztuylu@gmail.com
