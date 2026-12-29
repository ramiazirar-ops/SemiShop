# Contexte de construction : le dossier application (docker build -f services/passerelle/Dockerfile .)
FROM python:3.14.10-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY commun /tmp/commun
COPY services/passerelle/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt \
    && pip install --no-cache-dir --no-deps /tmp/commun \
    && rm -rf /tmp/commun /tmp/requirements.txt

COPY VERSION /app/VERSION
COPY services/passerelle/passerelle /app/passerelle

ENV SERVER_PORT=8083

RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin semishop
USER semishop

EXPOSE 8083

CMD ["uvicorn", "passerelle.main:app", "--host", "0.0.0.0", "--port", "8083", "--workers", "1", "--no-access-log"]
