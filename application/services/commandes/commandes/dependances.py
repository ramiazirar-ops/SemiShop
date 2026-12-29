"""Dependances FastAPI des routes : service metier, parametres et corps brut."""

from typing import Annotated

from fastapi import Depends, Request
from semishop_commun.base import Connexion

from commandes.client_catalogue import ClientCatalogue
from commandes.config import Parametres
from commandes.depot_clients import DepotClients
from commandes.depot_commandes import DepotCommandes
from commandes.depot_paiements import DepotPaiements
from commandes.service_commandes import ServiceCommandes


def obtenir_parametres(requete: Request) -> Parametres:
    parametres: Parametres = requete.app.state.parametres
    return parametres


def obtenir_service(connexion: Connexion, requete: Request) -> ServiceCommandes:
    """Un service par requete, branche sur la connexion (et la transaction) de la requete."""
    parametres: Parametres = requete.app.state.parametres
    catalogue: ClientCatalogue = requete.app.state.catalogue
    return ServiceCommandes(
        DepotCommandes(connexion),
        DepotClients(connexion),
        DepotPaiements(connexion),
        catalogue,
        parametres.taux_tva,
    )


async def corps_brut(requete: Request) -> bytes:
    return await requete.body()


Service = Annotated[ServiceCommandes, Depends(obtenir_service)]
Reglages = Annotated[Parametres, Depends(obtenir_parametres)]
Corps = Annotated[bytes, Depends(corps_brut)]
