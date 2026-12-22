"""/ozet komutu: notu toplar, özetletir ve krediyi düşer."""

import asyncio
import logging

from aiogram import Bot, F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from aiogram.utils.chat_action import ChatActionSender

import ayarlar
import dosya_okuyucu
import ozetleyici
import sinirlar
import veritabani
from komutlar.genel import KREDI_BITTI

router = Router()
router.message.filter(F.chat.type == "private")

# Telegram bir mesajda en fazla 4096 karakter kabul eder. Emojiler Telegram'da
# 2 karakter sayılabildiği için biraz pay bırakıyoruz.
MESAJ_BOYU = 3500

# Şu anda özeti hazırlanan kullanıcılar. Aynı kişi iki özeti birden başlatamaz.
ozeti_hazirlananlar = set()

DUGMELER = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="✨ Özetle", callback_data="ozetle"),
            InlineKeyboardButton(text="❌ İptal", callback_data="iptal"),
        ]
    ]
)


class OzetAdimi(StatesGroup):
    """Kullanıcının hangi aşamada olduğunu tutar.

    aiogram bu bilgiyi ve yanındaki notu yalnızca bellekte (RAM) saklar.
    Bot kapanınca hepsi silinir.
    """

    not_bekleniyor = State()


@router.message(Command("ozet"))
async def ozet_komutu(mesaj: Message, state: FSMContext):
    """Özet almaya uygunsa kullanıcıdan notunu ister."""
    kredi = veritabani.kredi_getir(mesaj.from_user.id)

    if kredi is None:
        await mesaj.answer("Seni henüz tanımıyorum. Başlamak için /start yaz.")
        return
    if kredi == 0:
        await mesaj.answer(KREDI_BITTI)
        return
    if not ayarlar.OPENAI_API_KEY:
        await mesaj.answer("Özet özelliği henüz açık değil. Biraz sonra tekrar dene.")
        return

    # Yarım kalmış eski bir not varsa onu at, temiz başla.
    await state.clear()
    await state.set_state(OzetAdimi.not_bekleniyor)
    await mesaj.answer(
        "Notunu buraya yapıştır ya da PDF / .txt dosyası gönder. "
        "Uzunsa birkaç mesajda gönderebilirsin.\n\n"
        f"Sınır: {ayarlar.MAKS_KARAKTER} karakter, dosya başına "
        f"{ayarlar.MAKS_DOSYA_MB} MB.\n\n"
        "🔒 Notun, özetlenmesi için yurt dışındaki OpenAI'a gönderilir ve bizde "
        "saklanmaz. Kişisel bilgi içeren not gönderme. Ayrıntı: /gizlilik\n"
        "Vazgeçersen: /iptal"
    )


@router.message(Command("iptal"))
async def iptal_komutu(mesaj: Message, state: FSMContext):
    """Gönderilen notu bellekten siler."""
    await state.clear()
    await mesaj.answer("Tamam, notunu sildim. Yeni özet için /ozet yaz.")


@router.message(OzetAdimi.not_bekleniyor, F.text, ~F.text.startswith("/"))
async def metin_geldi(mesaj: Message, state: FSMContext):
    """Kullanıcının yapıştırdığı metni nota ekler."""
    await nota_ekle(mesaj, state, mesaj.text)


@router.message(OzetAdimi.not_bekleniyor, F.document)
async def dosya_geldi(mesaj: Message, state: FSMContext, bot: Bot):
    """PDF ya da .txt dosyasını belleğe indirir ve metnini nota ekler."""
    dosya = mesaj.document
    maks_bayt = ayarlar.MAKS_DOSYA_MB * 1024 * 1024

    # Boyutu indirmeden önce kontrol ediyoruz.
    if dosya.file_size is None or dosya.file_size > maks_bayt:
        await mesaj.answer(f"Dosya en fazla {ayarlar.MAKS_DOSYA_MB} MB olabilir.")
        return

    try:
        async with ChatActionSender.typing(bot=bot, chat_id=mesaj.chat.id):
            # Hedef dosya yolu vermediğimiz için diske değil belleğe iner.
            icerik = await bot.download(dosya)
            metin = await dosya_okuyucu.metne_cevir(dosya.file_name, icerik.read())
    except dosya_okuyucu.DosyaHatasi as hata:
        await mesaj.answer(str(hata))
        return

    # Dosya okunurken kullanıcı /iptal yazmış olabilir.
    if await state.get_state() == OzetAdimi.not_bekleniyor.state:
        await nota_ekle(mesaj, state, metin)


async def nota_ekle(mesaj, state, metin):
    """Gelen parçayı saklar, parçalar bitince "Özetle" düğmesini gösterir."""
    veri = await state.get_data()
    parcalar = veri.get("parcalar", {})
    toplam = sum(len(parca) for parca in parcalar.values()) + len(metin)

    if toplam > ayarlar.MAKS_KARAKTER:
        # Uzun not 20 mesajla gelebilir, uyarıyı her birinde tekrarlama.
        if not veri.get("sinir_uyarisi"):
            await state.update_data(sinir_uyarisi=True)
            await mesaj.answer(
                f"Bu kısmı ekleyemedim: not {ayarlar.MAKS_KARAKTER} karakteri "
                "aşıyor. Şimdiye kadar gelen kısmı özetleyebilir ya da /ozet "
                "yazıp daha kısa bir notla baştan başlayabilirsin."
            )
        return

    # Mesaj numarasıyla saklıyoruz, çünkü parçalar karışık sırayla işlenebilir.
    parcalar[mesaj.message_id] = metin
    await state.update_data(parcalar=parcalar, son_parca=mesaj.message_id)

    # Telegram uzun metni birkaç mesaja böler. Her biri için ayrı cevap vermemek
    # adına biraz bekliyoruz. Bu sırada yeni parça geldiyse cevabı o verecek.
    await asyncio.sleep(ayarlar.PARCA_BEKLEME)
    veri = await state.get_data()
    if veri.get("son_parca") != mesaj.message_id:
        return

    toplam = sum(len(parca) for parca in veri["parcalar"].values())
    await mesaj.answer(
        f"Notunu aldım: {toplam} karakter.\n"
        "Devamı varsa gönder, bittiyse düğmeye bas. (1 kredi)",
        reply_markup=DUGMELER,
    )
    await suresi_dolunca_sil(state, mesaj.message_id)


async def suresi_dolunca_sil(state, son_parca):
    """Düğmeye hiç basılmazsa notu bellekte sonsuza kadar tutmaz."""
    await asyncio.sleep(ayarlar.NOT_OMRU)
    veri = await state.get_data()
    if veri.get("son_parca") == son_parca:
        await state.clear()


@router.callback_query(OzetAdimi.not_bekleniyor, F.data == "iptal")
async def iptal_dugmesi(dugme: CallbackQuery, state: FSMContext):
    await state.clear()
    await dugme.answer()
    await dugme.message.edit_text("Notunu sildim. Yeni özet için /ozet yaz.")


@router.callback_query(OzetAdimi.not_bekleniyor, F.data == "ozetle")
async def ozetle_dugmesi(dugme: CallbackQuery, state: FSMContext, bot: Bot):
    """Krediyi düşer, özeti hazırlar ve gönderir. Hata olursa krediyi geri verir."""
    kullanici_id = dugme.from_user.id
    veri = await state.get_data()

    # Parçaları mesaj numarasına göre sıralayıp tek metin yap.
    parcalar = veri.get("parcalar", {})
    metin = "\n".join(parcalar[numara] for numara in sorted(parcalar)).strip()

    # Önce engelleri kontrol et. show_alert, ekranda küçük bir pencere açar.
    if len(metin) < ayarlar.MIN_KARAKTER:
        await dugme.answer(
            f"Not çok kısa. En az {ayarlar.MIN_KARAKTER} karakter gönder.",
            show_alert=True,
        )
        return
    if kullanici_id in ozeti_hazirlananlar:
        await dugme.answer("Önceki özetin hâlâ hazırlanıyor.", show_alert=True)
        return
    if engel := sinirlar.ozet_engeli(kullanici_id):
        await dugme.answer(engel, show_alert=True)
        return
    # Krediyi baştan ayırıyoruz ki aynı krediyle iki özet başlatılamasın.
    if not veritabani.kredi_harca(kullanici_id):
        await dugme.answer("Kredin kalmadı. 🙏", show_alert=True)
        return

    # Başarısız denemeler de sayılır, çünkü onlar da OpenAI'da ücret doğurabilir.
    sinirlar.gunluk_ozetler.arttir(kullanici_id)
    ozeti_hazirlananlar.add(kullanici_id)
    basarili = False
    try:
        # Not artık bu fonksiyondaki "metin" değişkeninde, bellekten silebiliriz.
        await state.clear()
        await dugme.answer()
        await dugme.message.edit_text("⏳ Özetin hazırlanıyor, bir dakika sürebilir.")

        # Kullanıcı beklerken sohbette "yazıyor..." görünür.
        async with ChatActionSender.typing(bot=bot, chat_id=kullanici_id):
            ozet = await ozetleyici.ozetle(metin)

        for parca in ozetleyici.bol(ozet, MESAJ_BOYU):
            await dugme.message.answer(parca)
        basarili = True
    except Exception as hata:
        # Sadece hatanın türünü yazıyoruz. Hata metninde not ya da anahtarın
        # bir kısmı geçebilir.
        logging.error("Özet başarısız: %s", type(hata).__name__)
    finally:
        # finally, bot özet sırasında Ctrl+C ile kapatılsa bile çalışır.
        ozeti_hazirlananlar.discard(kullanici_id)
        if not basarili:
            veritabani.kredi_iade_et(kullanici_id)

    if basarili:
        kredi = veritabani.kredi_getir(kullanici_id)
        await dugme.message.edit_text(f"✅ Özetin hazır. Kalan kredin: {kredi}")
        return

    # Kullanıcı notu baştan yapıştırmak zorunda kalmasın diye geri koyuyoruz.
    # Bu arada yeni bir /ozet başlattıysa ona dokunmuyoruz.
    if await state.get_state() is None:
        await state.set_state(OzetAdimi.not_bekleniyor)
        await state.set_data(veri)
        await dugme.message.edit_text(
            "Özeti hazırlayamadım, kredin geri verildi. "
            "Biraz sonra düğmeye basıp tekrar deneyebilirsin.",
            reply_markup=DUGMELER,
        )
        await suresi_dolunca_sil(state, veri.get("son_parca"))


# --- Yukarıdakilerin hiçbirine uymayanlar. Bu yüzden dosyanın en sonunda. ---


@router.callback_query()
async def eski_dugme(dugme: CallbackQuery):
    await dugme.answer("Bu düğmenin süresi doldu. /ozet yazıp yeniden başla.")


@router.message(OzetAdimi.not_bekleniyor)
async def okunamayan_mesaj(mesaj: Message):
    await mesaj.answer(
        "Bunu okuyamıyorum. Metin yapıştır, PDF ya da .txt gönder. "
        "Vazgeçtiysen /iptal yaz."
    )


@router.message(StateFilter(None))
async def anlasilmayan_mesaj(mesaj: Message):
    await mesaj.answer("Not özetletmek için /ozet, yardım için /start yaz.")
