"""Kullanıcı ve kredi bilgisini SQLite dosyasında tutar.

Tabloda sadece iki bilgi var: Telegram kullanıcı kimliği ve kalan kredi.
İsim, mesaj ya da ders notu kaydetmiyoruz.
"""

import os
import sqlite3
from contextlib import closing

import ayarlar


def baglan():
    """Veritabanı dosyasına bağlanır. Dosya yoksa SQLite kendisi oluşturur."""
    return sqlite3.connect(ayarlar.VERITABANI_YOLU)


# Aşağıdaki fonksiyonlarda iki "with" görevi var:
#   closing(...)  -> iş bitince bağlantıyı kapatır
#   with baglanti -> hata yoksa değişikliği kaydeder, hata varsa geri alır


def tabloyu_olustur():
    """Tablo yoksa oluşturur. Bot her açıldığında çağrılması zararsızdır."""
    with closing(baglan()) as baglanti, baglanti:
        baglanti.execute(
            """
            CREATE TABLE IF NOT EXISTS kullanicilar (
                kullanici_id INTEGER PRIMARY KEY,
                kredi        INTEGER NOT NULL CHECK (kredi >= 0)
            )
            """
        )
    # 600: dosyayı sadece bu bilgisayardaki senin hesabın okuyup yazabilir.
    os.chmod(ayarlar.VERITABANI_YOLU, 0o600)


def kullanici_ekle(kullanici_id):
    """Yeni kullanıcıyı başlangıç kredisiyle ekler.

    Kullanıcı yeni eklendiyse True, zaten kayıtlıysa False döner.
    """
    with closing(baglan()) as baglanti, baglanti:
        # OR IGNORE: kullanıcı zaten varsa hiçbir şey yapma.
        # Bu sayede tekrar tekrar /start yazan kişi yeniden kredi kazanamaz.
        # Soru işaretleri, değerleri SQL'e güvenli biçimde yerleştirir.
        sonuc = baglanti.execute(
            "INSERT OR IGNORE INTO kullanicilar (kullanici_id, kredi) VALUES (?, ?)",
            (kullanici_id, ayarlar.BASLANGIC_KREDISI),
        )
        # rowcount, eklenen satır sayısıdır: yeni kullanıcıda 1, eskide 0.
        return sonuc.rowcount == 1


def kredi_getir(kullanici_id):
    """Kalan krediyi döner. Kullanıcı kayıtlı değilse None döner."""
    with closing(baglan()) as baglanti:
        satir = baglanti.execute(
            "SELECT kredi FROM kullanicilar WHERE kullanici_id = ?",
            (kullanici_id,),
        ).fetchone()
    return satir[0] if satir else None


def kredi_harca(kullanici_id):
    """1 kredi düşer. Kredi yetmiyorsa hiçbir şey yapmaz ve False döner."""
    with closing(baglan()) as baglanti, baglanti:
        # Kontrol ve düşme tek SQL komutunda. İki istek aynı anda gelse bile
        # son kredi iki kez harcanamaz.
        sonuc = baglanti.execute(
            "UPDATE kullanicilar SET kredi = kredi - 1 "
            "WHERE kullanici_id = ? AND kredi > 0",
            (kullanici_id,),
        )
        return sonuc.rowcount == 1


def kredi_iade_et(kullanici_id):
    """Özet başarısız olursa düşülen 1 krediyi geri verir."""
    with closing(baglan()) as baglanti, baglanti:
        baglanti.execute(
            "UPDATE kullanicilar SET kredi = kredi + 1 WHERE kullanici_id = ?",
            (kullanici_id,),
        )


def kullanici_sil(kullanici_id):
    """Kullanıcının kaydını tamamen siler."""
    with closing(baglan()) as baglanti, baglanti:
        baglanti.execute(
            "DELETE FROM kullanicilar WHERE kullanici_id = ?", (kullanici_id,)
        )
