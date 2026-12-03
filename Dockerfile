FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py storage.py media_utils.py consent_archive.py reply_formatter.py voice_utils.py ./
RUN useradd --system --create-home appuser && mkdir -p /app/data && chown -R appuser:appuser /app
USER appuser

# Long polling: webhook va public HTTP port kerak emas.
CMD ["python", "main.py"]