"""Droits d'acces de l'API et middlewares d'authentification et de limitation de debit."""

from enum import Enum

from semishop_commun.erreurs import ErreurMetier, reponse_erreur
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

from passerelle.jwt_service import Identite, ServiceJwt
from passerelle.limiteur import LimiteurDebit, adresse_cliente

ROLE_GESTIONNAIRE = "GESTIONNAIRE"
PREFIXE_BEARER = "Bearer "


class Acces(Enum):
    """Niveau d'acces demande par une route."""

    PUBLIC = "public"
    AUTHENTIFIE = "authentifie"
    GESTIONNAIRE = "gestionnaire"


def est_chemin_api(chemin: str) -> bool:
    return chemin.startswith("/api")


def _sous_arbre(chemin: str, racine: str) -> bool:
    return chemin == racine or chemin.startswith(racine + "/")


def acces_requis(methode: str, chemin: str) -> Acces:
    """Niveau d'acces d'une requete de l'API, dans l'ordre des regles."""
    if methode == "POST" and chemin == "/api/auth/login":
        return Acces.PUBLIC
    if methode == "GET" and _sous_arbre(chemin, "/api/catalogue"):
        return Acces.PUBLIC
    if _sous_arbre(chemin, "/api/admin"):
        return Acces.GESTIONNAIRE
    return Acces.AUTHENTIFIE


def refus(acces: Acces, identite: Identite | None) -> ErreurMetier | None:
    """Erreur 401 ou 403 si l'appelant n'a pas le droit, sinon None."""
    if acces is Acces.PUBLIC:
        return None
    if identite is None:
        return ErreurMetier(401, "NON_AUTHENTIFIE", "Authentification requise.")
    if acces is Acces.GESTIONNAIRE and identite.role != ROLE_GESTIONNAIRE:
        return ErreurMetier(403, "ACCES_REFUSE", "Vous n'avez pas les droits requis.")
    return None


def extraire_jeton(en_tete: str | None) -> str | None:
    """Jeton d'un en-tete `Authorization: Bearer <jeton>`, sinon None."""
    if en_tete is not None and en_tete.startswith(PREFIXE_BEARER):
        return en_tete[len(PREFIXE_BEARER) :]
    return None


def identite_requise(request: Request) -> Identite:
    """Identite de l'appelant ; erreur 401 si la requete est anonyme."""
    identite = getattr(request.state, "identite", None)
    if not isinstance(identite, Identite):
        raise ErreurMetier(401, "NON_AUTHENTIFIE", "Authentification requise.")
    return identite


class Authentification(BaseHTTPMiddleware):
    """Lit le jeton puis applique les droits sur les chemins de l'API."""

    def __init__(self, app: ASGIApp, service_jwt: ServiceJwt) -> None:
        super().__init__(app)
        self._service_jwt = service_jwt

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if not est_chemin_api(request.url.path):
            return await call_next(request)
        jeton = extraire_jeton(request.headers.get("authorization"))
        identite = self._service_jwt.authentifier(jeton) if jeton is not None else None
        request.state.identite = identite
        erreur = refus(acces_requis(request.method, request.url.path), identite)
        if erreur is not None:
            return reponse_erreur(erreur.statut, erreur.code, erreur.message)
        return await call_next(request)


class LimitationDebit(BaseHTTPMiddleware):
    """Refuse avec 429 les requetes de l'API d'une adresse qui depasse son debit."""

    def __init__(self, app: ASGIApp, limiteur: LimiteurDebit) -> None:
        super().__init__(app)
        self._limiteur = limiteur

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if not est_chemin_api(request.url.path):
            return await call_next(request)
        source = request.client.host if request.client else None
        adresse = adresse_cliente(request.headers.get("x-forwarded-for"), source)
        if not self._limiteur.autoriser(adresse):
            return Response(
                content=b"Too Many Requests",
                status_code=429,
                headers={"content-type": "text/plain"},
            )
        return await call_next(request)
