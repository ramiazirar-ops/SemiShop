"""Routes des commandes et du paiement."""

from typing import Annotated

from fastapi import APIRouter, Header
from semishop_commun.json_io import JsonReponse
from starlette.responses import Response

from commandes import compteurs, validation
from commandes.dependances import Corps, Reglages, Service
from commandes.documentation import REPONSES_ERREURS, corps_de_requete
from commandes.schemas import (
    CommandeReponse,
    PaiementReponse,
    PaiementRequete,
    commande_en_reponse,
    paiement_en_reponse,
)

routeur = APIRouter(prefix="/commandes", tags=["commandes"], responses=REPONSES_ERREURS)

EnteteClient = Annotated[str | None, Header(alias="X-Client-Id")]


@routeur.post(
    "", status_code=201, response_model=CommandeReponse, summary="Valider le panier en commande"
)
def valider(service: Service, reglages: Reglages, x_client_id: EnteteClient = None) -> Response:
    entete = validation.lire_en_tete_client(x_client_id)
    client_id = validation.resoudre_client(entete, reglages.client_par_defaut)
    commande = service.valider_commande(client_id)
    compteurs.COMMANDES_CREEES.labels(statut=commande.statut).inc()
    return JsonReponse(commande_en_reponse(commande, service.taux_tva), status_code=201)


@routeur.get("", response_model=list[CommandeReponse], summary="Lister mes commandes")
def mes_commandes(
    service: Service, reglages: Reglages, x_client_id: EnteteClient = None
) -> Response:
    entete = validation.lire_en_tete_client(x_client_id)
    client_id = validation.resoudre_client(entete, reglages.client_par_defaut)
    commandes = service.mes_commandes(client_id)
    return JsonReponse([commande_en_reponse(c, service.taux_tva) for c in commandes])


@routeur.get("/{reference}", response_model=CommandeReponse, summary="Detail d'une commande")
def detail(
    reference: str, service: Service, reglages: Reglages, x_client_id: EnteteClient = None
) -> Response:
    entete = validation.lire_en_tete_client(x_client_id)
    client_id = validation.resoudre_client(entete, reglages.client_par_defaut)
    commande = service.detail_commande(client_id, reference)
    return JsonReponse(commande_en_reponse(commande, service.taux_tva))


@routeur.post(
    "/{reference}/paiement",
    response_model=PaiementReponse,
    summary="Payer une commande",
    openapi_extra=corps_de_requete(PaiementRequete),
)
def payer(
    reference: str,
    service: Service,
    reglages: Reglages,
    corps: Corps,
    x_client_id: EnteteClient = None,
) -> Response:
    entete = validation.lire_en_tete_client(x_client_id)
    moyen = validation.valider_texte_obligatoire(validation.lire_corps(corps), "moyen")
    client_id = validation.resoudre_client(entete, reglages.client_par_defaut)
    paiement, commande = service.payer(client_id, reference, moyen)
    return JsonReponse(paiement_en_reponse(paiement, commande, service.taux_tva))
