"""Veritabanı ve komut testleri. Telegram'a bağlanmaz, token istemez.

Çalıştırmak için ana klasörde: python -m unittest discover testler
"""

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

# Testler alt klasörde olduğu için ana klasörü Python'a tanıtıyoruz.
sys.path.insert(0, str(Path(__file__).parent.parent))

import ayarlar
import veritabani
from komutlar import genel


def sahte_mesaj(kullanici_id):
    """Telegram mesajını taklit eder. answer() gönderilen cevabı hatırlar."""
    return SimpleNamespace(
        from_user=SimpleNamespace(id=kullanici_id), answer=AsyncMock()
    )


def cevap(mesaj):
    """Botun bu mesaja verdiği son cevabın metni."""
    return mesaj.answer.call_args.args[0]


class KrediTestleri(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        # Her test boş ve geçici bir veritabanıyla başlar, gerçek bot.db'ye dokunmaz.
        self.klasor = tempfile.TemporaryDirectory()
        self.addCleanup(self.klasor.cleanup)
        ayarlar.VERITABANI_YOLU = Path(self.klasor.name) / "test.db"
        ayarlar.BASLANGIC_KREDISI = 5
        veritabani.tabloyu_olustur()

    def test_tekrar_eklenen_kullanici_yeni_kredi_almaz(self):
        self.assertTrue(veritabani.kullanici_ekle(1))
        ayarlar.BASLANGIC_KREDISI = 99
        self.assertFalse(veritabani.kullanici_ekle(1))
        self.assertEqual(veritabani.kredi_getir(1), 5)

    def test_kredi_bot_yeniden_baslayinca_korunur(self):
        veritabani.kullanici_ekle(1)
        veritabani.tabloyu_olustur()
        self.assertEqual(veritabani.kredi_getir(1), 5)

    async def test_start_ilk_ve_ikinci_kez(self):
        mesaj = sahte_mesaj(1)
        await genel.start_komutu(mesaj)
        self.assertIn("5 ücretsiz kredi", cevap(mesaj))
        await genel.start_komutu(mesaj)
        self.assertIn("Tekrar merhaba", cevap(mesaj))
        self.assertEqual(veritabani.kredi_getir(1), 5)

    async def test_kredi_komutu(self):
        mesaj = sahte_mesaj(1)
        await genel.kredi_komutu(mesaj)
        self.assertIn("/start", cevap(mesaj))
        veritabani.kullanici_ekle(1)
        await genel.kredi_komutu(mesaj)
        self.assertEqual(cevap(mesaj), "Kalan kredin: 5")

    async def test_gizlilik_iletisim_adresini_gosterir(self):
        ayarlar.ILETISIM = "@ornek_destek"
        mesaj = sahte_mesaj(1)
        await genel.gizlilik_komutu(mesaj)
        self.assertIn("@ornek_destek", cevap(mesaj))

    def test_veritabani_dosyasini_sadece_sahibi_okur(self):
        izin = ayarlar.VERITABANI_YOLU.stat().st_mode & 0o777
        self.assertEqual(izin, 0o600)


if __name__ == "__main__":
    unittest.main()
