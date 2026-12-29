"""Routes d'authentification : connexion, profil, deconnexion."""

import re
from decimal import Decimal
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from semishop_commun.erreurs import Detail, ErreurMetier, requete_invalide
from semishop_commun.json_io import JsonReponse, lire_json
from starlette.responses import Response

from passerelle.jwt_service import Identite, ServiceJwt
from passerelle.modeles_api import (
    REPONSES_ERREUR,
    ConnexionReponse,
    ConnexionRequete,
    MoiReponse,
    corps_documente,
)
from passerelle.relais import Corps
from passerelle.securite import identite_requise
from passerelle.utilisateurs import DepotComptes

routeur = APIRouter(prefix="/api/auth", tags=["Authentification"])

MESSAGE_VIDE = "must not be blank"
MESSAGE_COURRIEL = "must be a well-formed email address"
_ATOME = r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+"
_ETIQUETTE = r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
_MOTIF_COURRIEL = re.compile(rf"{_ATOME}(?:\.{_ATOME})*@{_ETIQUETTE}(?:\.{_ETIQUETTE})*")


def _service_jwt(request: Request) -> ServiceJwt:
    service = request.app.state.service_jwt
    assert isinstance(service, ServiceJwt)
    return service


def _depot_comptes(request: Request) -> DepotComptes:
    depot = request.app.state.depot_comptes
    assert isinstance(depot, DepotComptes)
    return depot


JwtDepend = Annotated[ServiceJwt, Depends(_service_jwt)]
ComptesDepend = Annotated[DepotComptes, Depends(_depot_comptes)]
IdentiteDepend = Annotated[Identite, Depends(identite_requise)]


def _texte(valeur: Any) -> str | None:
    """Valeur lue comme texte : les nombres et booleens sont convertis, le reste est refuse."""
    if valeur is None or isinstance(valeur, str):
        return valeur
    if isinstance(valeur, bool):
        return "true" if valeur else "false"
    if isinstance(valeur, int | Decimal):
        return str(valeur)
    raise _corps_illisible()


def _corps_illisible() -> ErreurMetier:
    return requete_invalide("REQUETE_INVALIDE", "Corps de requete illisible.")


def _lire_corps_connexion(octets: bytes) -> tuple[str | None, str | None]:
    try:
        contenu = lire_json(octets)
    except ValueError:
        raise _corps_illisible() from None
    if not isinstance(contenu, dict):
        raise _corps_illisible()
    return _texte(contenu.get("email")), _texte(contenu.get("password"))


def _erreurs_courriel(email: str | None) -> list[Detail]:
    erreurs: list[Detail] = []
    if email is not None and email != "" and not _MOTIF_COURRIEL.fullmatch(email):
        erreurs.append(Detail("email", MESSAGE_COURRIEL))
    if email is None or email.strip() == "":
        erreurs.append(Detail("email", MESSAGE_VIDE))
    return erreurs


def valider_connexion(email: str | None, mot_de_passe: str | None) -> None:
    """Erreur 400 VALIDATION si un champ est vide ou si le courriel est mal forme."""
    details = _erreurs_courriel(email)
    if mot_de_passe is None or mot_de_passe.strip() == "":
        details.append(Detail("password", MESSAGE_VIDE))
    if details:
        raise requete_invalide("VALIDATION", "Requete invalide.", sorted(details, key=_cle))


def _cle(detail: Detail) -> tuple[str, str]:
    return (detail.champ, detail.raison)


@routeur.post(
    "/login",
    response_model=ConnexionReponse,
    responses=REPONSES_ERREUR,
    openapi_extra=corps_documente(ConnexionRequete),
    summary="Connexion",
)
def connecter(corps: Corps, comptes: ComptesDepend, service_jwt: JwtDepend) -> Response:
    email, mot_de_passe = _lire_corps_connexion(corps)
    valider_connexion(email, mot_de_passe)
    assert email is not None and mot_de_passe is not None
    compte = comptes.authentifier(email, mot_de_passe)
    if compte is None:
        raise ErreurMetier(401, "IDENTIFIANTS_INVALIDES", "Identifiants invalides.")
    jeton = service_jwt.generer(compte.email, compte.role, compte.client_id)
    return JsonReponse({"token": jeton, "role": compte.role})


@routeur.get("/me", response_model=MoiReponse, responses=REPONSES_ERREUR, summary="Profil")
def profil(identite: IdentiteDepend, comptes: ComptesDepend) -> Response:
    compte = comptes.chercher(identite.email)
    if compte is None:
        contenu = {
            "email": identite.email,
            "role": identite.role,
            "clientId": identite.client_id,
            "nom": "",
            "prenom": "",
        }
    else:
        contenu = {
            "email": compte.email,
            "role": compte.role,
            "clientId": compte.client_id,
            "nom": compte.nom,
            "prenom": compte.prenom,
        }
    return JsonReponse(contenu)


@routeur.post("/logout", status_code=204, responses=REPONSES_ERREUR, summary="Deconnexion")
def deconnecter(identite: IdentiteDepend, service_jwt: JwtDepend) -> Response:
    service_jwt.revoquer(identite)
    return Response(status_code=204)
