"""Point d'entree de la passerelle : assemble les routes, les middlewares et les comptes."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from semishop_commun.config import lire_version, profil_dev
from semishop_commun.erreurs import installer_gestionnaires
from semishop_commun.journaux import JournalAcces, configurer_journaux
from semishop_commun.metriques import installer_metriques
from semishop_commun.sante import installer_sante
from starlette.middleware.cors import CORSMiddleware

from passerelle import (
    proxy_boutique,
    routes_admin,
    routes_auth,
    routes_catalogue,
    routes_commandes,
    routes_panier,
)
from passerelle.config import SECRET_PAR_DEFAUT, Configuration, lire_configuration
from passerelle.jwt_service import ServiceJwt
from passerelle.limiteur import LimiteurDebit
from passerelle.relais import ClientsAval, creer_clients
from passerelle.securite import Authentification, LimitationDebit
from passerelle.utilisateurs import DepotComptes

NOM_SERVICE = "passerelle"
journal = logging.getLogger("passerelle")


def verifier_secret(configuration: Configuration) -> None:
    """Refuse de demarrer hors profil de developpement avec le secret par defaut."""
    if configuration.secret_jwt != SECRET_PAR_DEFAUT:
        return
    if not profil_dev():
        raise RuntimeError(
            "JWT_SECRET utilise la valeur de developpement par defaut hors profil dev/docker. "
            "Definir la variable d'environnement JWT_SECRET avec un secret propre a "
            "l'environnement."
        )
    journal.warning(
        "JWT_SECRET utilise la valeur de developpement par defaut : "
        "a surcharger via la variable d'environnement JWT_SECRET hors dev."
    )


def creer_application(
    configuration: Configuration | None = None, clients: ClientsAval | None = None
) -> FastAPI:
    """Construit la passerelle ; `clients` permet de remplacer les services aval."""
    configuration = configuration or lire_configuration()
    verifier_secret(configuration)
    clients = clients or creer_clients(configuration)

    @asynccontextmanager
    async def cycle_de_vie(_app: FastAPI) -> AsyncIterator[None]:
        yield
        clients.fermer()

    app = FastAPI(
        title="SemiShop Passerelle",
        version=lire_version(),
        openapi_url="/v3/api-docs",
        docs_url="/swagger-ui.html",
        redoc_url=None,
        swagger_ui_oauth2_redirect_url=None,
        redirect_slashes=False,
        lifespan=cycle_de_vie,
    )
    app.state.clients = clients
    app.state.service_jwt = ServiceJwt(
        configuration.secret_jwt, configuration.validite_jwt_secondes
    )
    app.state.depot_comptes = DepotComptes(
        configuration.fichier_utilisateurs,
        configuration.fichier_utilisateurs_charge,
        actif=profil_dev(),
    )
    installer_gestionnaires(
        app,
        "Erreur interne de la passerelle.",
        code_lecture="REQUETE_INVALIDE",
        message_lecture="Corps de requete illisible.",
        avec_details=False,
    )
    installer_sante(app)
    for routeur in (
        routes_auth.routeur,
        routes_catalogue.routeur,
        routes_panier.routeur,
        routes_commandes.routeur,
        routes_admin.routeur,
    ):
        app.include_router(routeur)
    _installer_middlewares(app, configuration)
    app.include_router(proxy_boutique.routeur)
    app.add_middleware(JournalAcces)
    return app


def _installer_middlewares(app: FastAPI, configuration: Configuration) -> None:
    """Du plus interne au plus externe : droits, CORS, limitation de debit, mesures."""
    service_jwt = app.state.service_jwt
    app.add_middleware(Authentification, service_jwt=service_jwt)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=configuration.origines_cors,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["*"],
        allow_credentials=configuration.cors_avec_identifiants,
        max_age=600,
    )
    limiteur = LimiteurDebit(configuration.debit_moyen, configuration.debit_rafale)
    app.add_middleware(LimitationDebit, limiteur=limiteur)
    installer_metriques(app, NOM_SERVICE)


configurer_journaux(NOM_SERVICE)
app = creer_application()
