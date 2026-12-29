"""Routes d'administration des commandes (le controle du role est fait par la passerelle)."""

from fastapi import APIRouter
from semishop_commun.json_io import JsonReponse
from starlette.responses import Response

from commandes import validation
from commandes.dependances import Corps, Service
from commandes.documentation import REPONSES_ERREURS, corps_de_requete
from commandes.schemas import ChangementStatutRequete, CommandeReponse, commande_en_reponse

routeur = APIRouter(prefix="/admin/commandes", tags=["administration"], responses=REPONSES_ERREURS)


@routeur.get("", response_model=list[CommandeReponse], summary="Lister les commandes")
def lister(service: Service, statut: str | None = None) -> Response:
    commandes = service.commandes_admin(statut)
    return JsonReponse([commande_en_reponse(c, service.taux_tva) for c in commandes])


@routeur.put(
    "/{reference}/statut",
    response_model=CommandeReponse,
    summary="Changer le statut d'une commande",
    openapi_extra=corps_de_requete(ChangementStatutRequete),
)
def changer_statut(reference: str, service: Service, corps: Corps) -> Response:
    statut = validation.valider_texte_obligatoire(validation.lire_corps(corps), "statut")
    commande = service.changer_statut(reference, statut)
    return JsonReponse(commande_en_reponse(commande, service.taux_tva))
