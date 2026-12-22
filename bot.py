"""Botun başlangıç noktası. Çalıştırmak için: python bot.py"""

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramNetworkError, TelegramUnauthorizedError
from aiogram.types import BotCommand
from aiogram.utils.token import TokenValidationError

import ayarlar
import veritabani
from komutlar import genel


async def main():
    veritabani.tabloyu_olustur()

    bot = Bot(token=ayarlar.BOT_TOKEN)

    # Dispatcher, gelen her mesajı doğru komut fonksiyonuna yönlendirir.
    dispatcher = Dispatcher()
    dispatcher.include_router(genel.router)

    try:
        # Telegram'da "/" yazınca açılan komut menüsü.
        await bot.set_my_commands(
            [
                BotCommand(command="start", description="Botu başlat"),
                BotCommand(command="kredi", description="Kalan kredini göster"),
                BotCommand(command="gizlilik", description="Verilerin hakkında bilgi"),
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
