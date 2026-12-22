"""/start, /kredi ve /gizlilik komutları."""

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

import ayarlar
import veritabani

# Router, birbiriyle ilgili komutları bir arada tutar. bot.py bunu bota ekler.
router = Router()

# Sadece birebir sohbetlere cevap ver, gruplara değil.
router.message.filter(F.chat.type == "private")


@router.message(CommandStart())
async def start_komutu(mesaj: Message):
    """Kullanıcıyı karşılar, ilk gelişiyse başlangıç kredisini tanımlar."""
    kullanici_id = mesaj.from_user.id
    yeni_mi = veritabani.kullanici_ekle(kullanici_id)
    kredi = veritabani.kredi_getir(kullanici_id)

    if yeni_mi:
        karsilama = f"Merhaba! 👋 Hesabına {kredi} ücretsiz kredi tanımladım."
    else:
        karsilama = f"Tekrar merhaba! 👋 Kalan kredin: {kredi}."

    await mesaj.answer(
        f"{karsilama}\n\n"
        "Ben ders notlarını maddeler halinde özetleyen bir botum. "
        "Her başarılı özet 1 kredi harcar.\n\n"
        "Komutlar:\n"
        "/kredi - kalan kredini gösterir\n"
        "/gizlilik - hangi bilgini neden tuttuğumuzu anlatır\n"
        "/ozet - not özetler (çok yakında)"
    )


@router.message(Command("kredi"))
async def kredi_komutu(mesaj: Message):
    """Kullanıcının kalan kredisini gösterir."""
    kredi = veritabani.kredi_getir(mesaj.from_user.id)

    if kredi is None:
        await mesaj.answer("Seni henüz tanımıyorum. Başlamak için /start yaz.")
    elif kredi == 0:
        await mesaj.answer("Kredin bitmiş görünüyor. 🙏")
    else:
        await mesaj.answer(f"Kalan kredin: {kredi}")


@router.message(Command("gizlilik"))
async def gizlilik_komutu(mesaj: Message):
    """Hangi verinin neden tutulduğunu açıklar.

    /ozet eklendiğinde bu metin de güncellenmeli: notlar OpenAI'a gidecek.
    """
    await mesaj.answer(
        "🔒 Gizlilik\n\n"
        "Ne saklıyoruz: Telegram kullanıcı kimliğin (bir sayı) ve kalan kredin.\n"
        "Neden: Kredini takip edebilmek için.\n"
        "Ne saklamıyoruz: Adın, mesajların ve ders notların.\n"
        "Kiminle paylaşıyoruz: Bu sürümde kimseyle.\n\n"
        "Verini öğrenmek, düzelttirmek veya sildirmek için: "
        f"{ayarlar.ILETISIM or 'bot sahibine yaz'}"
    )
