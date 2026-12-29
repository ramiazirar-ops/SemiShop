"""Application FastAPI du service commandes."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from semishop_commun.base import base_disponible, creer_pool, fermer_pool
from semishop_commun.config import lire_version
from semishop_commun.erreurs import installer_gestionnaires
from semishop_commun.http_client import client_http
from semishop_commun.journaux import JournalAcces, configurer_journaux
from semishop_commun.metriques import installer_metriques
from semishop_commun.migrations import appliquer_migrations
from semishop_commun.sante import installer_sante

from commandes import routes_admin, routes_commandes, routes_panier
from commandes.client_catalogue import ClientCatalogue
from commandes.config import lire_parametres

NOM_SERVICE = "commandes"


@asynccontextmanager
async def demarrage(app: FastAPI) -> AsyncIterator[None]:
    """Ouvre la base, applique les migrations et prepare le client du catalogue."""
    parametres = lire_parametres()
    pool = creer_pool(
        parametres.db_url, parametres.db_user, parametres.db_password, parametres.db_pool_max
    )
    appliquer_migrations(pool, parametres.dossier_migrations)
    http = client_http(
        parametres.catalogue_base_url, parametres.catalogue_delai_ms, parametres.catalogue_delai_ms
    )
    app.state.parametres = parametres
    app.state.catalogue = ClientCatalogue(http)
    try:
        yield
    finally:
        http.close()
        fermer_pool()


def creer_application(avec_base: bool = True) -> FastAPI:
    """Assemble l'application ; sans base, les dependances sont fournies par l'appelant."""
    if avec_base:
        configurer_journaux(NOM_SERVICE)
    app = FastAPI(
        title="SemiShop Commandes",
        version=lire_version(),
        openapi_url="/v3/api-docs",
        docs_url="/swagger-ui.html",
        redoc_url=None,
        swagger_ui_oauth2_redirect_url=None,
        redirect_slashes=False,
        lifespan=demarrage if avec_base else None,
    )
    app.add_middleware(JournalAcces)
    installer_metriques(app, NOM_SERVICE)
    installer_gestionnaires(
        app,
        "Erreur interne du service.",
        code_lecture="REQUETE_INVALIDE",
        message_lecture="Requete mal formee.",
        avec_details=False,
    )
    installer_sante(app, base_disponible if avec_base else None, avec_composants=True)
    app.include_router(routes_panier.routeur)
    app.include_router(routes_commandes.routeur)
    app.include_router(routes_admin.routeur)
    return app


app = creer_application()
