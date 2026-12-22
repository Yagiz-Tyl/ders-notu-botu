"""PDF ve .txt dosyalarının içindeki metni çıkarır. Dosyalar diske yazılmaz."""

import asyncio
import sys

import ayarlar
import pdf_ayikla

# Aynı anda en fazla 2 PDF işlensin, bilgisayar yorulmasın.
pdf_sirasi = asyncio.Semaphore(2)


class DosyaHatasi(Exception):
    """Dosya okunamadı. İçindeki mesaj doğrudan kullanıcıya gösterilir."""


async def metne_cevir(dosya_adi, veri):
    """Dosyanın baytlarını metne çevirir. Okuyamazsa DosyaHatasi verir."""
    # Dosya adına güvenmiyoruz: gerçek PDF'ler hep "%PDF-" ile başlar.
    if veri.startswith(b"%PDF-"):
        metin = await pdf_oku(veri)
        if len(metin.strip()) < ayarlar.MIN_KARAKTER:
            raise DosyaHatasi(
                "Bu PDF'te yeterli metin bulamadım. Taranmış sayfa ya da fotoğraf "
                "olabilir, onları henüz okuyamıyorum."
            )
        return metin

    if (dosya_adi or "").lower().endswith(".txt"):
        return txt_oku(veri)

    raise DosyaHatasi("Sadece PDF ve .txt dosyalarını okuyabiliyorum.")


def txt_oku(veri):
    """Metin dosyasını okur. Türkçe karakterler için sık kullanılan kodlamaları dener."""
    # Bu iki bayt, dosyanın UTF-16 olduğunu söyleyen işarettir.
    if veri.startswith((b"\xff\xfe", b"\xfe\xff")):
        return veri.decode("utf-16", errors="ignore")
    # Düz metinde sıfır baytı olmaz. Varsa bu, adı .txt yapılmış başka bir dosyadır.
    if b"\x00" in veri:
        raise DosyaHatasi("Bu dosya düz metin gibi görünmüyor.")
    try:
        return veri.decode("utf-8-sig")
    except UnicodeDecodeError:
        # Eski Windows dosyalarındaki Türkçe kodlama.
        return veri.decode("cp1254", errors="ignore")


async def pdf_oku(veri):
    """PDF'i ayrı bir işlemde okutur, uzun sürerse o işlemi kapatır."""
    async with pdf_sirasi:
        islem = await asyncio.create_subprocess_exec(
            sys.executable,
            pdf_ayikla.__file__,
            str(ayarlar.MAKS_KARAKTER),
            str(ayarlar.MAKS_SAYFA),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
            env={},  # Token ve API anahtarı bu işleme hiç verilmez.
        )
        try:
            cikti, _ = await asyncio.wait_for(
                islem.communicate(veri), timeout=ayarlar.PDF_SURESI
            )
        except TimeoutError:
            raise DosyaHatasi("Bu PDF'i okumak çok uzun sürdü. Daha küçüğünü dene.")
        finally:
            # returncode None ise işlem hâlâ çalışıyordur.
            if islem.returncode is None:
                islem.kill()
                await islem.wait()

    if islem.returncode == pdf_ayikla.SIFRELI:
        raise DosyaHatasi("Bu PDF şifreli. Şifresiz halini gönder.")
    if islem.returncode == pdf_ayikla.COK_SAYFALI:
        raise DosyaHatasi(f"PDF en fazla {ayarlar.MAKS_SAYFA} sayfa olabilir.")
    if islem.returncode != 0:
        raise DosyaHatasi("Bu PDF'i açamadım, bozuk olabilir.")
    return cikti.decode("utf-8")
