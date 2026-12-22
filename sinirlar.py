"""Kötüye kullanımı ve beklenmedik OpenAI faturasını önleyen sınırlar.

Sayılar yalnızca bellekte (RAM) tutulur, veritabanına yazılmaz.
Bot yeniden başlayınca sıfırlanır.
"""

import logging
import time
from datetime import date

from aiogram import BaseMiddleware

import ayarlar


class Sayac:
    """Kullanıcı başına sayar, yeni gün ya da yeni dakika başlayınca sıfırlanır."""

    def __init__(self, donem_bul):
        # donem_bul: şu anki dönemi (bugünü ya da bu dakikayı) dönen fonksiyon.
        self.donem_bul = donem_bul
        self.donem = donem_bul()
        self.sayilar = {}

    def yenile(self):
        """Dönem değiştiyse bütün sayıları siler."""
        if self.donem != self.donem_bul():
            self.donem = self.donem_bul()
            self.sayilar = {}

    def arttir(self, kullanici_id):
        """Kullanıcının sayısını 1 arttırır ve yeni sayıyı döner."""
        self.yenile()
        self.sayilar[kullanici_id] = self.sayilar.get(kullanici_id, 0) + 1
        return self.sayilar[kullanici_id]


gunluk_ozetler = Sayac(date.today)
dakikalik_mesajlar = Sayac(lambda: int(time.time() // 60))


def ozet_engeli(kullanici_id):
    """Günlük sınır dolduysa kullanıcıya gösterilecek açıklamayı, yoksa None döner."""
    gunluk_ozetler.yenile()

    if gunluk_ozetler.sayilar.get(kullanici_id, 0) >= ayarlar.KISI_GUNLUK_SINIR:
        logging.warning("Kişisel günlük sınır doldu: kullanıcı %s", kullanici_id)
        return "Bugünkü özet sınırına ulaştın. Yarın devam edebilirsin."

    # Bütün kullanıcıların bugünkü toplamı. Faturanın üst sınırını bu belirler.
    if sum(gunluk_ozetler.sayilar.values()) >= ayarlar.BOT_GUNLUK_SINIR:
        logging.warning("Botun toplam günlük sınırı doldu")
        return "Bot bugün çok yoğun. Yarın tekrar dene."

    return None


class HizSiniri(BaseMiddleware):
    """Her mesajdan önce çalışır, çok hızlı mesaj gönderenleri durdurur.

    Middleware: komut fonksiyonuna varmadan önce geçilen kontrol noktası.
    """

    async def __call__(self, handler, event, data):
        kullanici_id = event.from_user.id
        sayi = dakikalik_mesajlar.arttir(kullanici_id)

        if sayi <= ayarlar.DAKIKALIK_MESAJ_SINIRI:
            return await handler(event, data)  # Sorun yok, devam et.

        # Uyarıyı dakikada bir kez gönder, gerisine sessiz kal.
        if sayi == ayarlar.DAKIKALIK_MESAJ_SINIRI + 1:
            logging.warning("Hız sınırı aşıldı: kullanıcı %s", kullanici_id)
            await event.answer("Çok hızlı gidiyorsun. Bir dakika sonra tekrar dene.")
