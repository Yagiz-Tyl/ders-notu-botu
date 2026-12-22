#!/bin/bash
# Botu tek komutla kurar ve başlatır:  bash baslat.sh
# İlk çalıştırmada kurulumu yapar, sonrakilerde doğrudan botu açar.

# Hangi klasörden çağrılırsa çağrılsın, proje klasöründe çalış.
cd "$(dirname "$0")" || exit 1

if ! python3 -c 'import sys; sys.exit(not (3, 11) <= sys.version_info[:2] <= (3, 15))' 2>/dev/null; then
    echo "Python 3.11 ile 3.15 arası bir sürüm gerekli."
    echo "https://www.python.org/downloads/ adresinden kur, yeni bir Terminal aç ve tekrar dene."
    exit 1
fi

# Paketler bilgisayarın geneline değil, bu klasördeki .venv içine kurulur.
if [ ! -d .venv ]; then
    echo "İlk kurulum yapılıyor, birkaç dakika sürebilir..."
    python3 -m venv .venv || exit 1
fi
.venv/bin/pip install --quiet --disable-pip-version-check -r requirements.txt || exit 1

# .env yoksa örnekten oluştur ve düzenlemesi için aç.
if [ ! -f .env ]; then
    cp .env.example .env
    chmod 600 .env  # Bu dosyayı sadece senin hesabın okuyabilsin.
    echo "Açılan .env dosyasına anahtarlarını yaz, kaydet ve 'bash baslat.sh' komutunu tekrar çalıştır."
    open -e .env 2>/dev/null
    exit 0
fi

echo "Bot başlıyor. Durdurmak için Ctrl+C."
.venv/bin/python bot.py
