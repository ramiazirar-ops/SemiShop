"""Journaux JSON au format ECS (une ligne par evenement) et journal d'acces."""

import json
import logging
import sys
import time
import traceback
import uuid
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from semishop_commun import config

VERSION_ECS = "8.11.0"
EN_TETE_TRACE = "X-Request-Id"
CLE_TRACE_SCOPE = "trace_id"

_trace_courante: ContextVar[str | None] = ContextVar("trace_courante", default=None)

journal_acces = logging.getLogger("acces")


def identifiant_trace() -> str | None:
    """Identifiant de trace de la requete en cours (None hors requete)."""
    return _trace_courante.get()


def _horodatage(secondes: float) -> str:
    instant = datetime.fromtimestamp(secondes, UTC)
    return instant.strftime("%Y-%m-%dT%H:%M:%S") + f".{instant.microsecond // 1000:03d}Z"


class FormatEcs(logging.Formatter):
    """Transforme un enregistrement en une ligne JSON ECS."""

    def format(self, record: logging.LogRecord) -> str:
        ligne: dict[str, Any] = {
            "@timestamp": _horodatage(record.created),
            "log.level": record.levelname,
            "message": record.getMessage(),
            "service.name": config.nom_service_journaux(),
            "ecs.version": VERSION_ECS,
            "log.logger": record.name,
        }
        champs = getattr(record, "champs", None)
        if isinstance(champs, dict):
            ligne.update(champs)
        trace = identifiant_trace()
        if trace and "trace.id" not in ligne:
            ligne["trace.id"] = trace
        if record.exc_info and record.exc_info[0] is not None:
            ligne["error.type"] = record.exc_info[0].__name__
            ligne["error.message"] = str(record.exc_info[1])
            ligne["error.stack_trace"] = "".join(traceback.format_exception(*record.exc_info))
        return json.dumps(ligne, ensure_ascii=False, separators=(",", ":"))


def configurer_journaux(service: str) -> None:
    """Envoie tous les journaux, uvicorn compris, en JSON sur la sortie standard."""
    config.definir_service(service)
    niveau = config.lire_env("LOG_LEVEL", "INFO").strip().upper() or "INFO"
    gestionnaire = logging.StreamHandler(sys.stdout)
    gestionnaire.setFormatter(FormatEcs())
    racine = logging.getLogger()
    racine.handlers = [gestionnaire]
    racine.setLevel(niveau)
    for nom in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        logger = logging.getLogger(nom)
        logger.handlers = []
        logger.propagate = True
    logging.getLogger("uvicorn.access").disabled = True
    for nom in ("httpx", "httpcore"):
        logging.getLogger(nom).setLevel(logging.WARNING)


class JournalAcces:
    """Middleware ASGI : une ligne de journal par requete HTTP traitee."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        entetes = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
        trace = entetes.get(EN_TETE_TRACE.lower()) or uuid.uuid4().hex
        scope.setdefault("state", {})[CLE_TRACE_SCOPE] = trace
        jeton = _trace_courante.set(trace)
        debut = time.perf_counter_ns()
        statut = 500

        async def envoyer(message: Message) -> None:
            nonlocal statut
            if message["type"] == "http.response.start":
                statut = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, envoyer)
        finally:
            duree = time.perf_counter_ns() - debut
            niveau = logging.ERROR if statut >= 500 else logging.INFO
            journal_acces.log(
                niveau,
                "requete traitee",
                extra={
                    "champs": {
                        "http.request.method": scope["method"],
                        "url.path": scope["path"],
                        "http.response.status_code": statut,
                        "event.duration": duree,
                        "trace.id": trace,
                    }
                },
            )
            _trace_courante.reset(jeton)
