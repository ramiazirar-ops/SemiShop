# SemiShop - service catalogue
# Contexte de construction : le dossier "application" (commun/, infra/, services/, VERSION).
FROM python:3.14.10-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY commun /tmp/commun
COPY services/catalogue/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt /tmp/commun \
    && rm -rf /tmp/commun /tmp/requirements.txt

COPY VERSION /app/VERSION
COPY services/catalogue/catalogue /app/catalogue

# Schema, puis jeu standard (source unique : infra/postgres)
COPY infra/postgres/migrations/referentiel_db/V1__schema.sql /app/migrations/referentiel_db/V1__schema.sql
COPY infra/postgres/jeux/standard/referentiel.sql /app/migrations/referentiel_db/V2__jeu_standard.sql

ENV SERVER_PORT=8081 \
    MIGRATIONS_DIR=/app/migrations/referentiel_db

RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin semishop
USER semishop

EXPOSE 8081

CMD ["uvicorn", "catalogue.main:app", "--host", "0.0.0.0", "--port", "8081", "--workers", "1", "--no-access-log"]
