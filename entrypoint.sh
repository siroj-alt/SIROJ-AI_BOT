#!/bin/sh
# Volume (/app/data) yozish ruxsatini to'g'rilab, botni cheklangan foydalanuvchi sifatida ishga tushiradi.
set -e
mkdir -p /app/data
if [ "$(id -u)" = "0" ]; then
    chown -R appuser:appuser /app/data 2>/dev/null || echo "ogohlantirish: /app/data egaligini o'zgartirib bo'lmadi"
    exec runuser -u appuser -- python /app/main.py
fi
exec python /app/main.py
