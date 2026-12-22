# Ders Notu Botu

Ders notlarını Türkçe maddeler halinde özetleyen, kredili Telegram botu.

| Komut | Ne yapar |
|---|---|
| `/start` | Karşılar, ilk gelişte ücretsiz kredi verir |
| `/ozet` | Yapıştırılan metni, PDF'i veya .txt dosyasını özetler (1 kredi) |
| `/kredi` | Kalan krediyi gösterir |
| `/iptal` | Gönderilen notu siler |
| `/gizlilik` | Hangi verinin neden kullanıldığını anlatır |
| `/sil` | Kullanıcının kaydını siler |

## Kurulum (Mac)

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

## Bir şey çalışmazsa

Bot, sorunun türünü Terminal'e yazar:

| Terminal'deki yazı | Anlamı |
|---|---|
| `Token geçersiz` | `.env` içindeki `BOT_TOKEN` yanlış |
| `AuthenticationError` | `OPENAI_API_KEY` yanlış |
| `RateLimitError` | OpenAI bakiyen bitmiş ya da çok hızlı istek gitmiş |
| `APIConnectionError` | İnternet bağlantısı sorunu |

Deneme sırasında kredin biterse `/sil`, sonra `/start` yazıp yeni kredi alabilirsin.

## Dosyalar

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

## Testler

Telegram'a ve OpenAI'a bağlanmaz, ücret doğurmaz:

```bash
.venv/bin/python -m unittest discover testler
```

## Saklanan veri

`bot.db` içinde yalnızca Telegram kullanıcı kimliği ve kalan kredi tutulur. Notlar özet hazırlanana
kadar bellekte durur, diske yazılmaz. Mac diskinin şifreli olması için Sistem Ayarları > Gizlilik ve
Güvenlik > FileVault açık olmalı.

## Lisans

Tüm hakları saklıdır. Kod yalnızca incelenmek üzere herkese açıktır; izinsiz kopyalanamaz,
dağıtılamaz veya kullanılamaz. Ayrıntılar: [LICENSE](LICENSE).
