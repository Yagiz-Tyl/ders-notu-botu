"""/start, /kredi ve /gizlilik komutları."""

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

import ayarlar
import veritabani

KREDI_BITTI = (
    "Ücretsiz kredilerin bitti. 🙏 Botu kullandığın için teşekkürler! "
    "Şimdilik yeni kredi alma seçeneği yok."
)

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
        "Ben ders notlarını maddeler halinde özetleyen, yapay zekâ kullanan "
        "bir botum. Her başarılı özet 1 kredi harcar.\n\n"
        "Nasıl kullanılır?\n"
        "1. /ozet yaz\n"
        "2. Notunu yapıştır ya da PDF / .txt dosyası gönder\n"
        "3. \"Özetle\" düğmesine bas\n\n"
        "Diğer komutlar:\n"
        "/kredi - kalan kredini gösterir\n"
        "/iptal - gönderdiğin notu siler\n"
        "/gizlilik - verilerin hakkında bilgi verir\n"
        "/sil - kaydını ve kredilerini siler\n\n"
        "Bot 18 yaş ve üzeri içindir. Yapay zekâ hata yapabilir, "
        "önemli bilgileri kendi notundan kontrol et."
    )


@router.message(Command("kredi"))
async def kredi_komutu(mesaj: Message):
    """Kullanıcının kalan kredisini gösterir."""
    kredi = veritabani.kredi_getir(mesaj.from_user.id)

    if kredi is None:
        await mesaj.answer("Seni henüz tanımıyorum. Başlamak için /start yaz.")
    elif kredi == 0:
        await mesaj.answer(KREDI_BITTI)
    else:
        await mesaj.answer(f"Kalan kredin: {kredi}")


@router.message(Command("gizlilik"))
async def gizlilik_komutu(mesaj: Message):
    """Hangi verinin neden tutulduğunu ve kime gittiğini açıklar."""
    await mesaj.answer(
        "🔒 Gizlilik\n\n"
        "Ne saklıyoruz: Telegram kullanıcı kimliğin (bir sayı) ve kalan kredin.\n"
        "Neden: Kredini takip edebilmek için.\n"
        "Ders notların: Özet hazırlanana kadar yalnızca bellekte durur, sonra "
        "silinir. Diske ya da veritabanına yazılmaz.\n"
        "Kötüye kullanımı önlemek için günlük özet sayın da geçici olarak "
        "bellekte tutulur. Sınırı aşarsan kimlik numaran bot sahibinin "
        "ekranında uyarı olarak görünür.\n\n"
        "Kiminle paylaşıyoruz: \"Özetle\" düğmesine bastığında notun, özetlenmesi "
        "için yurt dışındaki OpenAI şirketine gider. Adın ve kimliğin gönderilmez. "
        "OpenAI bu veriyi varsayılan olarak model eğitiminde kullanmadığını, "
        "kötüye kullanım denetimi için 30 güne kadar tutabildiğini belirtiyor.\n"
        "Bu yüzden notunda ad, telefon, sağlık bilgisi gibi kişisel bilgiler "
        "varsa göndermeden önce çıkar.\n\n"
        "Kaydını hemen silmek için /sil yaz. Diğer sorular için: "
        f"{ayarlar.ILETISIM or 'bot sahibine yaz'}"
    )


@router.message(Command("sil"))
async def sil_komutu(mesaj: Message):
    """Yanlışlıkla silmemek için önce onay ister."""
    onay = InlineKeyboardButton(text="Evet, kaydımı sil", callback_data="kaydimi_sil")
    await mesaj.answer(
        "Kimlik numaran ve kalan kredilerin silinecek. Bu işlem geri alınamaz. "
        "Emin misin? Vazgeçtiysen bir şey yapmana gerek yok.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[onay]]),
    )


@router.callback_query(F.data == "kaydimi_sil")
async def sil_dugmesi(dugme: CallbackQuery, state: FSMContext):
    """Veritabanındaki kaydı ve bellekteki notu siler."""
    veritabani.kullanici_sil(dugme.from_user.id)
    await state.clear()
    await dugme.answer()
    await dugme.message.edit_text("Kaydın silindi. Dönmek istersen /start yaz.")
