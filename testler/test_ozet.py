"""/ozet akışının testleri. Telegram'a ve OpenAI'a bağlanmaz, para harcamaz.

SahteBot, Telegram'a gidecek mesajları göndermek yerine bir listeye yazar.
Yapay zekâ cevabı da taklit edilir.
"""

import asyncio
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from aiogram import Bot, Dispatcher
from aiogram.types import CallbackQuery, Chat, Document, Message, Update, User

import ayarlar
import dosya_okuyucu
import ozetleyici
import sinirlar
import veritabani
from komutlar import genel, ozet

KULLANICI = 7
UZUN_NOT = "Fotosentez, bitkilerin ışık enerjisini kimyasal enerjiye çevirmesidir. " * 5


def pdf_yap(yazi):
    """Test için tek sayfalık, küçük ama gerçek bir PDF üretir."""
    icerik = f"BT /F1 12 Tf 20 100 Td ({yazi}) Tj ET".encode()
    nesneler = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 900 200] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(icerik), icerik),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    pdf = b"%PDF-1.4\n"
    adresler = b"0000000000 65535 f \n"  # Her nesnenin dosyada başladığı yer.
    for numara, nesne in enumerate(nesneler, start=1):
        adresler += b"%010d 00000 n \n" % len(pdf)
        pdf += b"%d 0 obj\n%s\nendobj\n" % (numara, nesne)
    return (
        pdf
        + b"xref\n0 6\n"
        + adresler
        + b"trailer << /Root 1 0 R /Size 6 >>\nstartxref\n%d\n%%%%EOF" % len(pdf)
    )


class SahteBot(Bot):
    """Telegram'a bağlanmayan bot. Göndereceği metinleri `giden` listesine yazar."""

    def __init__(self):
        super().__init__("123456:test")
        self.giden = []

    async def __call__(self, istek, request_timeout=None):
        if getattr(istek, "text", None):
            self.giden.append(istek.text)
        return True


class OzetTestleri(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        # Router'lar bir kez bağlanabildiği için dispatcher bütün testlerde ortak.
        cls.dispatcher = Dispatcher()
        cls.dispatcher.include_routers(genel.router, ozet.router)

    def setUp(self):
        klasor = tempfile.TemporaryDirectory()
        self.addCleanup(klasor.cleanup)

        # Ayarları test süresince değiştir, test bitince patch eski haline getirir.
        for ad, deger in {
            "VERITABANI_YOLU": Path(klasor.name) / "test.db",
            "BASLANGIC_KREDISI": 2,
            "OPENAI_API_KEY": "sahte",
            "PARCA_BEKLEME": 0.02,
            "NOT_OMRU": 0.3,
            "KISI_GUNLUK_SINIR": 10,
            "BOT_GUNLUK_SINIR": 100,
        }.items():
            degisiklik = patch.object(ayarlar, ad, deger)
            degisiklik.start()
            self.addCleanup(degisiklik.stop)

        self.model = AsyncMock(return_value=("• Hazır özet", 0.001))
        model_yamasi = patch.object(ozetleyici, "modele_sor", self.model)
        model_yamasi.start()
        self.addCleanup(model_yamasi.stop)

        veritabani.tabloyu_olustur()
        veritabani.kullanici_ekle(KULLANICI)
        sinirlar.gunluk_ozetler.sayilar.clear()
        self.dispatcher.storage.storage.clear()
        self.bot = SahteBot()
        self.numara = 0

    def mesaj(self, **alanlar):
        self.numara += 1
        return Message(
            message_id=self.numara,
            date=datetime.now(),
            chat=Chat(id=KULLANICI, type="private"),
            from_user=User(id=KULLANICI, is_bot=False, first_name="Test"),
            **alanlar,
        )

    async def gonder(self, bekle=0.06, **alanlar):
        """Kullanıcı mesaj göndermiş gibi yapar ve botun cevabını bekler."""
        guncelleme = Update(update_id=1, message=self.mesaj(**alanlar))
        gorev = asyncio.create_task(self.dispatcher.feed_update(self.bot, guncelleme))
        self.addCleanup(gorev.cancel)
        await asyncio.sleep(bekle)

    async def bas(self, dugme):
        """Kullanıcı düğmeye basmış gibi yapar."""
        basis = CallbackQuery(
            id="1",
            from_user=User(id=KULLANICI, is_bot=False, first_name="Test"),
            chat_instance="1",
            message=self.mesaj(text="düğmeli mesaj"),
            data=dugme,
        )
        guncelleme = Update(update_id=1, callback_query=basis)
        gorev = asyncio.create_task(self.dispatcher.feed_update(self.bot, guncelleme))
        self.addCleanup(gorev.cancel)
        await asyncio.sleep(0.06)

    def kredi(self):
        return veritabani.kredi_getir(KULLANICI)

    async def test_basarili_ozet_bir_kredi_duser(self):
        await self.gonder(text="/ozet")
        await self.gonder(text=UZUN_NOT)
        await self.bas("ozetle")
        self.assertIn("• Hazır özet", self.bot.giden)
        self.assertEqual(self.kredi(), 1)

    async def test_not_ozetten_sonra_bellekte_kalmaz(self):
        await self.gonder(text="/ozet")
        await self.gonder(text=UZUN_NOT)
        self.assertIn("Fotosentez", str(self.dispatcher.storage.storage))
        await self.bas("ozetle")
        self.assertNotIn("Fotosentez", str(self.dispatcher.storage.storage))

    async def test_dugmeye_basilmazsa_not_silinir(self):
        await self.gonder(text="/ozet")
        await self.gonder(text=UZUN_NOT, bekle=0.5)
        self.assertNotIn("Fotosentez", str(self.dispatcher.storage.storage))

    async def test_hata_olursa_kredi_geri_gelir_ve_tekrar_denenir(self):
        self.model.side_effect = RuntimeError("OpenAI kapalı")
        await self.gonder(text="/ozet")
        await self.gonder(text=UZUN_NOT)
        with self.assertLogs(level="ERROR"):
            await self.bas("ozetle")
        self.assertEqual(self.kredi(), 2)

        self.model.side_effect = None
        await self.bas("ozetle")
        self.assertIn("• Hazır özet", self.bot.giden)
        self.assertEqual(self.kredi(), 1)

    async def test_cift_tiklama_tek_kredi_harcar(self):
        await self.gonder(text="/ozet")
        await self.gonder(text=UZUN_NOT)
        await asyncio.gather(self.bas("ozetle"), self.bas("ozetle"))
        self.assertEqual(self.kredi(), 1)
        self.assertEqual(self.model.await_count, 1)

    async def test_parcalar_dogru_sirayla_birlesir_ve_tek_cevap_gelir(self):
        await self.gonder(text="/ozet")
        self.bot.giden.clear()
        await self.gonder(text="BİRİNCİ " + UZUN_NOT, bekle=0)
        await self.gonder(text="İKİNCİ " + UZUN_NOT)
        self.assertEqual(len(self.bot.giden), 1)
        await self.bas("ozetle")
        gonderilen = self.model.call_args.args[1]
        self.assertLess(gonderilen.index("BİRİNCİ"), gonderilen.index("İKİNCİ"))

    async def test_kredisi_bitene_nazikce_soylenir(self):
        veritabani.kredi_harca(KULLANICI)
        veritabani.kredi_harca(KULLANICI)
        self.assertFalse(veritabani.kredi_harca(KULLANICI))
        await self.gonder(text="/ozet")
        self.assertEqual(self.bot.giden, [genel.KREDI_BITTI])

    async def test_kisa_ve_cok_uzun_not(self):
        await self.gonder(text="/ozet")
        await self.gonder(text="kısa")
        await self.bas("ozetle")
        self.assertIn("çok kısa", self.bot.giden[-1])
        with patch.object(ayarlar, "MAKS_KARAKTER", 100):
            await self.gonder(text=UZUN_NOT)
        self.assertIn("ekleyemedim", self.bot.giden[-1])
        self.assertEqual(self.kredi(), 2)

    async def test_gunluk_sinir(self):
        for sinir in ("KISI_GUNLUK_SINIR", "BOT_GUNLUK_SINIR"):
            with patch.object(ayarlar, sinir, 0), self.assertLogs(level="WARNING"):
                await self.gonder(text="/ozet")
                await self.gonder(text=UZUN_NOT)
                await self.bas("ozetle")
        self.assertEqual(self.kredi(), 2)
        self.model.assert_not_awaited()

    async def test_hiz_siniri(self):
        fonksiyon = AsyncMock()
        olay = SimpleNamespace(from_user=SimpleNamespace(id=99), answer=AsyncMock())
        with patch.object(ayarlar, "DAKIKALIK_MESAJ_SINIRI", 3):
            with self.assertLogs(level="WARNING"):
                for _ in range(10):
                    await sinirlar.HizSiniri()(fonksiyon, olay, {})
        self.assertEqual(fonksiyon.await_count, 3)
        olay.answer.assert_awaited_once()

    async def test_sil_kaydi_siler(self):
        await self.gonder(text="/sil")
        self.assertEqual(self.kredi(), 2)  # Onay gelmeden silinmez.
        await self.bas("kaydimi_sil")
        self.assertIsNone(self.kredi())

    async def test_buyuk_dosya_indirilmeden_reddedilir(self):
        dosya = Document(file_id="a", file_unique_id="a", file_size=99_000_000)
        await self.gonder(text="/ozet")
        with patch.object(SahteBot, "download", AsyncMock()) as indir:
            await self.gonder(document=dosya)
        indir.assert_not_awaited()
        self.assertIn("en fazla", self.bot.giden[-1])


class MetinTestleri(unittest.IsolatedAsyncioTestCase):
    def test_bolme_metin_kaybetmez(self):
        metin = " ".join(f"kelime{i}" for i in range(5000))
        parcalar = ozetleyici.bol(metin, 1000)
        self.assertTrue(all(len(parca) <= 1000 for parca in parcalar))
        self.assertEqual(" ".join(parcalar), metin)

    async def test_uzun_metin_once_ara_notlara_cevrilir(self):
        model = AsyncMock(return_value=("ara not", 0))
        with patch.object(ozetleyici, "modele_sor", model):
            await ozetleyici.ozetle("kelime " * 5000)  # 35.000 karakter, 3 parça
        self.assertEqual(model.await_count, 4)

    async def test_pdf_okunur(self):
        yazi = "Hucre zari secici gecirgendir. " * 10
        metin = await dosya_okuyucu.metne_cevir("ders.pdf", pdf_yap(yazi))
        self.assertIn("secici gecirgendir", metin)

    async def test_turkce_txt_okunur(self):
        for kodlama in ("utf-8", "utf-8-sig", "utf-16", "cp1254"):
            metin = await dosya_okuyucu.metne_cevir("a.txt", "ğüşıöç".encode(kodlama))
            self.assertEqual(metin, "ğüşıöç")

    async def test_okunamayan_dosyalar_reddedilir(self):
        dosyalar = {
            "bos_sayfa.pdf": pdf_yap(""),
            "bozuk.pdf": b"%PDF-1.4 bozuk",
            "resim.png": b"\x89PNG",
            "sahte.pdf": b"MZ program",
            "sahte.txt": b"MZ\x00\x01",
        }
        for ad, veri in dosyalar.items():
            with self.subTest(ad), self.assertRaises(dosya_okuyucu.DosyaHatasi):
                await dosya_okuyucu.metne_cevir(ad, veri)

    async def test_takilan_pdf_zaman_asimina_ugrar(self):
        with patch.object(ayarlar, "PDF_SURESI", 0.01):
            with self.assertRaisesRegex(dosya_okuyucu.DosyaHatasi, "uzun sürdü"):
                await dosya_okuyucu.metne_cevir("a.pdf", pdf_yap("x"))


if __name__ == "__main__":
    unittest.main()
