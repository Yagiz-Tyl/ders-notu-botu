"""Botun başlangıç noktası. Çalıştırmak için: python bot.py"""

import asyncio
import logging
import sys
import traceback

from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramNetworkError, TelegramUnauthorizedError
from aiogram.types import BotCommand, ErrorEvent
from aiogram.utils.token import TokenValidationError

import ayarlar
import sinirlar
import veritabani
from komutlar import genel, ozet


async def beklenmeyen_hata(olay: ErrorEvent):
    """Yakalanmamış hataları yazar.

    Hata metni kullanıcının notunu içerebilir. Bu yüzden metni değil, sadece
    hatanın türünü ve kodun neresinde olduğunu yazıyoruz.
    """
    hata = olay.exception
    yer = traceback.extract_tb(hata.__traceback__)[-1]
    logging.error("Hata: %s (%s:%s)", type(hata).__name__, yer.filename, yer.lineno)


async def main():
    veritabani.tabloyu_olustur()

    bot = Bot(token=ayarlar.BOT_TOKEN)

    # Dispatcher, gelen her mesajı doğru komut fonksiyonuna yönlendirir.
    dispatcher = Dispatcher()
    # Sıra önemli: ozet.py'nin sonunda "diğer her şey" yakalayıcısı var.
    dispatcher.include_routers(genel.router, ozet.router)
    # Hız sınırı hem mesajlarda hem düğmelerde, her şeyden önce çalışsın.
    dispatcher.message.outer_middleware(sinirlar.HizSiniri())
    dispatcher.callback_query.outer_middleware(sinirlar.HizSiniri())
    dispatcher.errors.register(beklenmeyen_hata)

    try:
        # Telegram'da "/" yazınca açılan komut menüsü.
        await bot.set_my_commands(
            [
                BotCommand(command="ozet", description="Ders notu özetle"),
                BotCommand(command="iptal", description="Gönderdiğin notu sil"),
                BotCommand(command="start", description="Botu başlat"),
                BotCommand(command="kredi", description="Kalan kredini göster"),
                BotCommand(command="gizlilik", description="Verilerin hakkında bilgi"),
                BotCommand(command="sil", description="Kaydını sil"),
            ]
        )

        # Polling: bot sürekli "yeni mesaj var mı?" diye sorar.
        # Sunucu gerektirmez, kendi bilgisayarında çalışması için idealdir.
        await dispatcher.start_polling(bot)
    finally:
        # Hata olsa bile Telegram bağlantısını düzgün kapat.
        await bot.session.close()


if __name__ == "__main__":
    # Terminalde botun ne yaptığını görmek için. Mesaj içerikleri yazılmaz.
    logging.basicConfig(level=logging.INFO)

    if not ayarlar.BOT_TOKEN:
        sys.exit("BOT_TOKEN boş. .env dosyasını açıp BotFather'dan aldığın token'ı yaz.")

    if not ayarlar.OPENAI_API_KEY:
        print("Not: OPENAI_API_KEY boş, /ozet kapalı. Diğer komutlar çalışır.")

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        # Ctrl+C ile kapatınca uzun bir hata metni görünmesin.
        print("Bot durduruldu.")
    except (TokenValidationError, TelegramUnauthorizedError):
        # Token'ın kendisini ekrana yazmıyoruz: ekran görüntüsüyle sızabilir.
        sys.exit("Token geçersiz. .env içindeki BOT_TOKEN satırını kontrol et.")
    except TelegramNetworkError:
        sys.exit("Telegram'a ulaşılamadı. İnternet bağlantını kontrol et.")
