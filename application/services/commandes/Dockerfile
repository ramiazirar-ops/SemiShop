# SemiShop - service commandes
# Contexte de construction : le dossier "application" (commun/, infra/, services/, VERSION).
FROM python:3.14.10-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY commun /tmp/commun
COPY services/commandes/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt /tmp/commun \
    && rm -rf /tmp/commun /tmp/requirements.txt

COPY VERSION /app/VERSION
COPY services/commandes/commandes /app/commandes

# Schema, puis jeu standard (source unique : infra/postgres)
COPY infra/postgres/migrations/metier_db/V1__schema.sql /app/migrations/metier_db/V1__schema.sql
COPY infra/postgres/jeux/standard/metier.sql /app/migrations/metier_db/V2__jeu_standard.sql

ENV SERVER_PORT=8082 \
    MIGRATIONS_DIR=/app/migrations/metier_db

RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin semishop
USER semishop

EXPOSE 8082

CMD ["uvicorn", "commandes.main:app", "--host", "0.0.0.0", "--port", "8082", "--workers", "1", "--no-access-log"]
