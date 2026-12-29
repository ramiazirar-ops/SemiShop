"""Routes du panier."""

from typing import Annotated

from fastapi import APIRouter, Header
from semishop_commun.json_io import JsonReponse
from starlette.responses import Response

from commandes import validation
from commandes.dependances import Corps, Reglages, Service
from commandes.documentation import REPONSES_ERREURS, corps_de_requete
from commandes.schemas import (
    AjoutLigneRequete,
    CommandeReponse,
    QuantiteRequete,
    commande_en_reponse,
)

routeur = APIRouter(prefix="/panier", tags=["panier"], responses=REPONSES_ERREURS)

EnteteClient = Annotated[str | None, Header(alias="X-Client-Id")]


@routeur.get("", response_model=CommandeReponse, summary="Consulter le panier")
def consulter(service: Service, reglages: Reglages, x_client_id: EnteteClient = None) -> Response:
    entete = validation.lire_en_tete_client(x_client_id)
    client_id = validation.resoudre_client(entete, reglages.client_par_defaut)
    panier = service.consulter_panier(client_id)
    return JsonReponse(commande_en_reponse(panier, service.taux_tva))


@routeur.post(
    "/lignes",
    status_code=201,
    response_model=CommandeReponse,
    summary="Ajouter une ligne au panier",
    openapi_extra=corps_de_requete(AjoutLigneRequete),
)
def ajouter_ligne(
    service: Service, reglages: Reglages, corps: Corps, x_client_id: EnteteClient = None
) -> Response:
    entete = validation.lire_en_tete_client(x_client_id)
    demande = validation.valider_ajout_ligne(validation.lire_corps(corps))
    client_id = validation.resoudre_client(entete, reglages.client_par_defaut)
    panier = service.ajouter_ligne(client_id, demande.produit_id, demande.quantite)
    return JsonReponse(commande_en_reponse(panier, service.taux_tva), status_code=201)


@routeur.put(
    "/lignes/{id}",
    response_model=CommandeReponse,
    summary="Modifier la quantite d'une ligne",
    openapi_extra=corps_de_requete(QuantiteRequete),
)
def modifier_ligne(
    id: str, service: Service, reglages: Reglages, corps: Corps, x_client_id: EnteteClient = None
) -> Response:
    entete = validation.lire_en_tete_client(x_client_id)
    ligne_id = validation.lire_identifiant(id)
    demande = validation.valider_quantite(validation.lire_corps(corps))
    client_id = validation.resoudre_client(entete, reglages.client_par_defaut)
    panier = service.modifier_ligne(client_id, ligne_id, demande.quantite)
    return JsonReponse(commande_en_reponse(panier, service.taux_tva))


@routeur.delete("/lignes/{id}", status_code=204, summary="Retirer une ligne du panier")
def supprimer_ligne(
    id: str, service: Service, reglages: Reglages, x_client_id: EnteteClient = None
) -> Response:
    entete = validation.lire_en_tete_client(x_client_id)
    ligne_id = validation.lire_identifiant(id)
    client_id = validation.resoudre_client(entete, reglages.client_par_defaut)
    service.supprimer_ligne(client_id, ligne_id)
    return Response(status_code=204)
