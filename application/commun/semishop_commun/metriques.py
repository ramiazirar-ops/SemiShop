"""Metriques Prometheus : histogramme des requetes HTTP et route d'exposition."""

import time

from fastapi import FastAPI
from prometheus_client import CONTENT_TYPE_LATEST, REGISTRY, Histogram, generate_latest
from starlette.responses import Response
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from semishop_commun import config

NOM_HISTOGRAMME = "http_server_requests_seconds"
_ETIQUETTES = ("method", "uri", "status", "outcome", "application")


_histogramme_unique: Histogram | None = None


def _histogramme() -> Histogram:
    """Histogramme partage par toutes les applications du processus (cree une seule fois)."""
    global _histogramme_unique
    if _histogramme_unique is None:
        _histogramme_unique = Histogram(
            NOM_HISTOGRAMME,
            "Duree des requetes HTTP traitees par le serveur",
            _ETIQUETTES,
        )
    return _histogramme_unique


def _issue(statut: int) -> str:
    if statut >= 500:
        return "SERVER_ERROR"
    if statut >= 400:
        return "CLIENT_ERROR"
    if statut >= 300:
        return "REDIRECTION"
    if statut >= 200:
        return "SUCCESS"
    return "INFORMATIONAL"


class MesureRequetes:
    """Middleware ASGI : mesure la duree de chaque requete HTTP."""

    def __init__(self, app: ASGIApp, service: str) -> None:
        self.app = app
        self.service = service
        self.histogramme = _histogramme()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        debut = time.perf_counter()
        statut = 500

        async def envoyer(message: Message) -> None:
            nonlocal statut
            if message["type"] == "http.response.start":
                statut = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, envoyer)
        finally:
            route = scope.get("route")
            modele = getattr(route, "path", None) or "NOT_FOUND"
            self.histogramme.labels(
                method=scope["method"],
                uri=modele,
                status=str(statut),
                outcome=_issue(statut),
                application=self.service,
            ).observe(time.perf_counter() - debut)


def installer_metriques(app: FastAPI, service: str) -> None:
    """Mesure les requetes et expose `/actuator/prometheus` (alias `/metrics`)."""
    config.definir_service(service)
    app.add_middleware(MesureRequetes, service=service)

    def exposer() -> Response:
        return Response(generate_latest(REGISTRY), headers={"Content-Type": CONTENT_TYPE_LATEST})

    app.add_api_route("/actuator/prometheus", exposer, methods=["GET"], include_in_schema=False)
    app.add_api_route("/metrics", exposer, methods=["GET"], include_in_schema=False)
