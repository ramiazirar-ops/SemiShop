"""Routes du panier du client connecte."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from starlette.responses import Response

from passerelle.jwt_service import Identite
from passerelle.modeles_api import (
    REPONSES_ERREUR,
    CommandeReponse,
    LigneRequete,
    QuantiteRequete,
    corps_documente,
)
from passerelle.relais import EN_TETE_CLIENT, Commandes, Corps, lire_identifiant
from passerelle.securite import identite_requise

routeur = APIRouter(prefix="/api/panier", tags=["Panier"])

IdentiteDepend = Annotated[Identite, Depends(identite_requise)]


def _entetes(identite: Identite) -> dict[str, str]:
    return {EN_TETE_CLIENT: str(identite.client_id)}


@routeur.get("", response_model=CommandeReponse, responses=REPONSES_ERREUR, summary="Panier")
def voir_panier(identite: IdentiteDepend, commandes: Commandes) -> Response:
    return commandes.relayer("GET", "/panier", entetes=_entetes(identite))


@routeur.post(
    "/lignes",
    status_code=201,
    response_model=CommandeReponse,
    responses=REPONSES_ERREUR,
    openapi_extra=corps_documente(LigneRequete),
    summary="Ajout d'une ligne",
)
def ajouter_ligne(
    request: Request, corps: Corps, identite: IdentiteDepend, commandes: Commandes
) -> Response:
    return commandes.relayer(
        "POST",
        "/panier/lignes",
        corps=corps,
        type_contenu=request.headers.get("content-type"),
        entetes=_entetes(identite),
    )


@routeur.put(
    "/lignes/{id}",
    response_model=CommandeReponse,
    responses=REPONSES_ERREUR,
    openapi_extra=corps_documente(QuantiteRequete),
    summary="Modification de la quantite d'une ligne",
)
def modifier_ligne(
    id: str, request: Request, corps: Corps, identite: IdentiteDepend, commandes: Commandes
) -> Response:
    return commandes.relayer(
        "PUT",
        f"/panier/lignes/{lire_identifiant(id)}",
        corps=corps,
        type_contenu=request.headers.get("content-type"),
        entetes=_entetes(identite),
    )


@routeur.delete(
    "/lignes/{id}",
    status_code=204,
    responses=REPONSES_ERREUR,
    summary="Suppression d'une ligne",
)
def supprimer_ligne(id: str, identite: IdentiteDepend, commandes: Commandes) -> Response:
    return commandes.relayer(
        "DELETE", f"/panier/lignes/{lire_identifiant(id)}", entetes=_entetes(identite)
    )
