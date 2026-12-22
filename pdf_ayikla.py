"""PDF'ten metin çıkaran küçük yardımcı program. Elle çalıştırılmaz.

dosya_okuyucu.py bunu ayrı bir işlem (process) olarak başlatır. Böylece bozuk ya
da kötü niyetli bir PDF takılırsa sadece bu işlem kapatılır, bot çalışmaya
devam eder. PDF diske yazılmaz: veri standart girdiden gelir, metin standart
çıktıya gider.
"""

import io
import sys

from pypdf import PdfReader

# dosya_okuyucu.py bu çıkış kodlarına bakıp uygun mesajı seçer.
SIFRELI = 10
COK_SAYFALI = 11


def main():
    maks_karakter = int(sys.argv[1])
    maks_sayfa = int(sys.argv[2])

    pdf = PdfReader(io.BytesIO(sys.stdin.buffer.read()))
    if pdf.is_encrypted:
        sys.exit(SIFRELI)
    if len(pdf.pages) > maks_sayfa:
        sys.exit(COK_SAYFALI)

    metin = ""
    for sayfa in pdf.pages:
        metin += sayfa.extract_text() + "\n"
        # Sınır aşıldıysa kalan sayfaları okumaya gerek yok.
        if len(metin) > maks_karakter:
            break

    sys.stdout.buffer.write(metin.encode("utf-8", errors="ignore"))


if __name__ == "__main__":
    main()
