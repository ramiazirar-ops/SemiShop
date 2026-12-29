"""Application web SemiShop : pages rendues cote serveur."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from semishop_commun.http_client import client_http
from semishop_commun.journaux import JournalAcces, configurer_journaux
from semishop_commun.metriques import installer_metriques
from semishop_commun.sante import installer_sante
from starlette.exceptions import HTTPException
from starlette.responses import FileResponse, PlainTextResponse, Response
from starlette.staticfiles import StaticFiles

from boutique import vues_admin, vues_compte, vues_public
from boutique.config import Reglages, lire_reglages
from boutique.contexte import contexte_public
from boutique.rendu import creer_modeles

DOSSIER_STATIQUE = Path(__file__).parent / "static"
PREFIXES_STATIQUES = ("/static", "/products")


def page_introuvable(request: Request, exc: Exception) -> Response:
    """Chemin inconnu : page d'erreur de la boutique (statut 200), sauf fichiers statiques."""
    statut = exc.status_code if isinstance(exc, HTTPException) else 500
    if request.url.path.startswith(PREFIXES_STATIQUES) or statut not in (404, 405):
        return PlainTextResponse(str(getattr(exc, "detail", "")), status_code=statut)
    return contexte_public(request).page("introuvable.html")


def creer_application(
    reglages: Reglages | None = None, http: httpx.Client | None = None
) -> FastAPI:
    """Cree l'application ; `http` permet de remplacer le client de l'API (tests)."""
    reglages = reglages or lire_reglages()
    client = http or client_http(
        reglages.api_base_url, reglages.delai_connexion_ms, reglages.delai_lecture_ms
    )

    @asynccontextmanager
    async def duree_de_vie(_: FastAPI) -> AsyncIterator[None]:
        yield
        client.close()

    configurer_journaux("boutique")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    app = FastAPI(
        title="SemiShop Boutique",
        docs_url="/swagger-ui.html",
        redoc_url=None,
        openapi_url="/v3/api-docs",
        lifespan=duree_de_vie,
    )
    app.state.reglages = reglages
    app.state.http = client
    app.state.modeles = creer_modeles(reglages)

    app.add_middleware(JournalAcces)
    installer_metriques(app, "boutique")
    installer_sante(app)

    app.mount("/static", StaticFiles(directory=DOSSIER_STATIQUE), name="static")
    if reglages.base_produits.startswith("/"):
        dossier_photos = DOSSIER_STATIQUE / "products"
        app.mount(reglages.base_produits, StaticFiles(directory=dossier_photos), name="photos")

    @app.get("/favicon.svg", include_in_schema=False)
    def icone() -> FileResponse:
        return FileResponse(DOSSIER_STATIQUE / "favicon.svg", media_type="image/svg+xml")

    app.include_router(vues_public.routeur)
    app.include_router(vues_compte.routeur)
    app.include_router(vues_admin.routeur)
    app.add_exception_handler(404, page_introuvable)
    app.add_exception_handler(405, page_introuvable)
    return app


app = creer_application()
