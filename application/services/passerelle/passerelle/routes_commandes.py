"""Routes des commandes du client connecte."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from starlette.responses import Response

from passerelle.jwt_service import Identite
from passerelle.modeles_api import (
    REPONSES_ERREUR,
    CommandeReponse,
    PaiementReponse,
    PaiementRequete,
    corps_documente,
)
from passerelle.relais import EN_TETE_CLIENT, Commandes, Corps, segment
from passerelle.securite import identite_requise

routeur = APIRouter(prefix="/api/commandes", tags=["Commandes"])

IdentiteDepend = Annotated[Identite, Depends(identite_requise)]


def _entetes(identite: Identite) -> dict[str, str]:
    return {EN_TETE_CLIENT: str(identite.client_id)}


@routeur.post(
    "",
    status_code=201,
    response_model=CommandeReponse,
    responses=REPONSES_ERREUR,
    summary="Validation du panier",
)
def valider_panier(
    request: Request, corps: Corps, identite: IdentiteDepend, commandes: Commandes
) -> Response:
    return commandes.relayer(
        "POST",
        "/commandes",
        corps=corps,
        type_contenu=request.headers.get("content-type"),
        entetes=_entetes(identite),
    )


@routeur.get(
    "",
    response_model=list[CommandeReponse],
    responses=REPONSES_ERREUR,
    summary="Mes commandes",
)
def mes_commandes(identite: IdentiteDepend, commandes: Commandes) -> Response:
    return commandes.relayer("GET", "/commandes", entetes=_entetes(identite))


@routeur.get(
    "/{reference}",
    response_model=CommandeReponse,
    responses=REPONSES_ERREUR,
    summary="Detail d'une commande",
)
def detail_commande(reference: str, identite: IdentiteDepend, commandes: Commandes) -> Response:
    return commandes.relayer("GET", f"/commandes/{segment(reference)}", entetes=_entetes(identite))


@routeur.post(
    "/{reference}/paiement",
    response_model=PaiementReponse,
    responses=REPONSES_ERREUR,
    openapi_extra=corps_documente(PaiementRequete),
    summary="Paiement d'une commande",
)
def payer_commande(
    reference: str,
    request: Request,
    corps: Corps,
    identite: IdentiteDepend,
    commandes: Commandes,
) -> Response:
    return commandes.relayer(
        "POST",
        f"/commandes/{segment(reference)}/paiement",
        corps=corps,
        type_contenu=request.headers.get("content-type"),
        entetes=_entetes(identite),
    )
