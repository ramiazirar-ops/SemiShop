"""Erreurs metier et format d'erreur commun des services."""

import http
import logging
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import Response

from semishop_commun.journaux import CLE_TRACE_SCOPE
from semishop_commun.json_io import JsonReponse, formater_instant

journal = logging.getLogger("erreurs")


@dataclass(frozen=True)
class Detail:
    """Un element de la liste `details` d'une erreur."""

    champ: str
    raison: str


class ErreurMetier(Exception):
    """Erreur renvoyee au client sous la forme {code, message, details}."""

    def __init__(
        self, statut: int, code: str, message: str, details: Sequence[Detail] = ()
    ) -> None:
        super().__init__(message)
        self.statut = statut
        self.code = code
        self.message = message
        self.details: list[Detail] = list(details)


def introuvable(code: str, msg: str) -> ErreurMetier:
    """Erreur 404."""
    return ErreurMetier(404, code, msg)


def conflit(code: str, msg: str, details: Sequence[Detail] = ()) -> ErreurMetier:
    """Erreur 409."""
    return ErreurMetier(409, code, msg, details)


def requete_invalide(code: str, msg: str, details: Sequence[Detail] = ()) -> ErreurMetier:
    """Erreur 400."""
    return ErreurMetier(400, code, msg, details)


def regle_metier(code: str, msg: str) -> ErreurMetier:
    """Erreur 422."""
    return ErreurMetier(422, code, msg)


def corps_erreur(code: str, message: str, details: Sequence[Detail] = ()) -> dict[str, Any]:
    """Corps JSON d'erreur : trois cles dans l'ordre code, message, details."""
    return {
        "code": code,
        "message": message,
        "details": [{"champ": d.champ, "raison": d.raison} for d in details],
    }


def reponse_erreur(
    statut: int, code: str, message: str, details: Sequence[Detail] = ()
) -> Response:
    return JsonReponse(corps_erreur(code, message, details), status_code=statut)


def _corps_par_defaut(statut: int, chemin: str) -> dict[str, Any]:
    try:
        phrase = http.HTTPStatus(statut).phrase
    except ValueError:
        phrase = "Error"
    return {
        "timestamp": formater_instant(datetime.now(UTC)),
        "status": statut,
        "error": phrase,
        "path": chemin,
    }


def installer_gestionnaires(
    app: FastAPI,
    message_interne: str,
    *,
    code_lecture: str = "VALIDATION",
    message_lecture: str = "Parametre de type invalide.",
    avec_details: bool = True,
) -> None:
    """Branche les gestionnaires d'erreurs du socle sur l'application.

    - `ErreurMetier` : statut, code, message et details de l'erreur ;
    - erreurs de validation de FastAPI : 400 `code_lecture` / `message_lecture`
      (un detail par parametre fautif si `avec_details`) ;
    - route inconnue, methode non autorisee : corps d'erreur par defaut de la plateforme ;
    - toute autre exception : 500 `ERREUR_INTERNE` avec `message_interne`.
    """

    async def gerer_erreur_metier(_requete: Request, exc: Exception) -> Response:
        assert isinstance(exc, ErreurMetier)
        return reponse_erreur(exc.statut, exc.code, exc.message, exc.details)

    async def gerer_validation(_requete: Request, exc: Exception) -> Response:
        assert isinstance(exc, RequestValidationError)
        details: list[Detail] = []
        if avec_details:
            for erreur in exc.errors():
                chemin = [str(p) for p in erreur.get("loc", ())]
                champ = chemin[1] if len(chemin) > 1 else (chemin[0] if chemin else "")
                details.append(Detail(champ, "type attendu incorrect pour la valeur fournie"))
        return reponse_erreur(400, code_lecture, message_lecture, details)

    async def gerer_http(requete: Request, exc: Exception) -> Response:
        assert isinstance(exc, StarletteHTTPException)
        corps = _corps_par_defaut(exc.status_code, requete.url.path)
        reponse = JsonReponse(corps, status_code=exc.status_code)
        for nom, valeur in (exc.headers or {}).items():
            reponse.headers[nom] = valeur
        return reponse

    async def gerer_exception(requete: Request, exc: Exception) -> Response:
        champs: dict[str, str] = {}
        trace = requete.scope.get("state", {}).get(CLE_TRACE_SCOPE)
        if trace:
            champs["trace.id"] = trace
        journal.error("erreur inattendue", exc_info=exc, extra={"champs": champs})
        return reponse_erreur(500, "ERREUR_INTERNE", message_interne)

    app.add_exception_handler(ErreurMetier, gerer_erreur_metier)
    app.add_exception_handler(RequestValidationError, gerer_validation)
    app.add_exception_handler(StarletteHTTPException, gerer_http)
    app.add_exception_handler(Exception, gerer_exception)
