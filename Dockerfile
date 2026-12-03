FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py storage.py media_utils.py consent_archive.py reply_formatter.py voice_utils.py doc_editor.py features.py entrypoint.sh ./
RUN useradd --system --create-home appuser && mkdir -p /app/data \
    && chown -R appuser:appuser /app && chmod +x /app/entrypoint.sh

# Northflank volume (/app/data) odatda root egaligida ulanadi: entrypoint ruxsatni to'g'rilab,
# keyin botni oddiy appuser sifatida ishga tushiradi.
ENTRYPOINT ["/app/entrypoint.sh"]
