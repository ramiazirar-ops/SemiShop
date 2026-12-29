"""Point d'entree du service catalogue : `uvicorn catalogue.main:app`."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from psycopg import DataError, IntegrityError
from semishop_commun.base import base_disponible, creer_pool, fermer_pool
from semishop_commun.config import lire_version
from semishop_commun.erreurs import installer_gestionnaires, reponse_erreur
from semishop_commun.journaux import JournalAcces, configurer_journaux
from semishop_commun.metriques import installer_metriques
from semishop_commun.migrations import appliquer_migrations
from semishop_commun.sante import installer_sante
from starlette.responses import Response

from catalogue import routes_categories, routes_produits
from catalogue.config import lire_acces_base

NOM_SERVICE = "catalogue"


async def gerer_integrite(_requete: Request, _exc: Exception) -> Response:
    """Contrainte SQL non prevue : conflit d'integrite."""
    return reponse_erreur(
        409, "CONFLIT_INTEGRITE", "L'operation viole une contrainte d'integrite des donnees."
    )


@asynccontextmanager
async def cycle_de_vie(_app: FastAPI) -> AsyncIterator[None]:
    configurer_journaux(NOM_SERVICE)
    acces = lire_acces_base()
    pool = creer_pool(acces.url, acces.utilisateur, acces.mot_de_passe, acces.connexions_max)
    appliquer_migrations(pool, acces.dossier_migrations)
    try:
        yield
    finally:
        fermer_pool()


def creer_application(avec_base: bool = True) -> FastAPI:
    """Assemble l'application ; sans base, ni pool ni migrations ne sont ouverts."""
    app = FastAPI(
        title="SemiShop Catalogue",
        version=lire_version(),
        docs_url="/swagger-ui.html",
        redoc_url=None,
        swagger_ui_oauth2_redirect_url=None,
        openapi_url="/v3/api-docs",
        redirect_slashes=False,
        lifespan=cycle_de_vie if avec_base else None,
    )
    app.add_middleware(JournalAcces)
    installer_metriques(app, NOM_SERVICE)
    installer_sante(app, base_disponible if avec_base else None)
    installer_gestionnaires(app, "Une erreur interne est survenue.")
    app.add_exception_handler(IntegrityError, gerer_integrite)
    app.add_exception_handler(DataError, gerer_integrite)
    app.include_router(routes_produits.routeur)
    app.include_router(routes_categories.routeur)
    return app


app = creer_application()
