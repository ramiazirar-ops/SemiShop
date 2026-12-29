# SemiShop - service boutique
# Contexte de construction : le dossier "application" (commun/, services/, VERSION).
# Depuis ce dossier : docker build -f services/boutique/Dockerfile .
FROM python:3.14.10-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY commun /tmp/commun
COPY services/boutique/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt /tmp/commun \
    && rm -rf /tmp/commun /tmp/requirements.txt

COPY VERSION /app/VERSION
COPY services/boutique/boutique /app/boutique

RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin semishop
USER semishop

EXPOSE 8084

HEALTHCHECK --interval=15s --timeout=5s --start-period=60s --retries=10 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8084/actuator/health')"]

CMD ["uvicorn", "boutique.main:app", "--host", "0.0.0.0", "--port", "8084", "--workers", "1", "--no-access-log"]
