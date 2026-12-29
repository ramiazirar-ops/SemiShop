"""Routes HTTP des produits."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request, Response
from semishop_commun.base import Connexion
from semishop_commun.json_io import JsonReponse

from catalogue.config import parametres
from catalogue.depot_categories import DepotCategoriesPostgres
from catalogue.depot_produits import DepotProduitsPostgres
from catalogue.schemas import (
    DecrementRequete,
    DisponibiliteReponse,
    Erreur,
    PageReponse,
    ProduitReponse,
    ProduitRequete,
    corps_documente,
    disponibilite_en_json,
    page_en_json,
    produit_en_json,
)
from catalogue.service_produits import ServiceProduits
from catalogue.validation import (
    lire_entier_optionnel,
    lire_identifiant,
    valider_produit,
    valider_quantite,
)

ERREURS: dict[int | str, dict[str, Any]] = {
    400: {"model": Erreur, "description": "Requete invalide"},
    404: {"model": Erreur, "description": "Produit introuvable"},
    409: {"model": Erreur, "description": "Conflit"},
    500: {"model": Erreur, "description": "Erreur interne"},
}

routeur = APIRouter(prefix="/produits", tags=["produits"])


async def lire_corps(requete: Request) -> bytes:
    """Corps brut de la requete ; il est decode et controle par la route."""
    return await requete.body()


def fournir_service(connexion: Connexion) -> ServiceProduits:
    return ServiceProduits(
        DepotProduitsPostgres(connexion), DepotCategoriesPostgres(connexion), parametres()
    )


Service = Annotated[ServiceProduits, Depends(fournir_service)]
Corps = Annotated[bytes, Depends(lire_corps)]


@routeur.get(
    "",
    summary="Liste paginee et filtree des produits",
    response_model=PageReponse,
    responses={400: ERREURS[400], 500: ERREURS[500]},
)
def lister_produits(
    service: Service,
    categorie: str | None = None,
    q: str | None = None,
    grade: str | None = None,
    page: str | None = None,
    taille: str | None = None,
) -> Response:
    numero = lire_entier_optionnel("page", page)
    nombre = lire_entier_optionnel("taille", taille)
    resultat = service.lister(categorie, q, grade, numero, nombre)
    return JsonReponse(page_en_json(resultat))


@routeur.get(
    "/{id}",
    summary="Detail d'un produit",
    response_model=ProduitReponse,
    responses={400: ERREURS[400], 404: ERREURS[404], 500: ERREURS[500]},
)
def detail_produit(id: str, service: Service) -> Response:
    produit = service.detail(lire_identifiant("id", id))
    return JsonReponse(produit_en_json(produit))


@routeur.get(
    "/{id}/disponibilite",
    summary="Disponibilite d'un produit (stock, prix, TVA, actif)",
    response_model=DisponibiliteReponse,
    responses={400: ERREURS[400], 404: ERREURS[404], 500: ERREURS[500]},
)
def disponibilite_produit(id: str, service: Service) -> Response:
    disponibilite = service.disponibilite(lire_identifiant("id", id))
    return JsonReponse(disponibilite_en_json(disponibilite))


@routeur.post(
    "",
    status_code=201,
    summary="Cree un produit (back-office)",
    response_model=ProduitReponse,
    responses={400: ERREURS[400], 409: ERREURS[409], 500: ERREURS[500]},
    openapi_extra=corps_documente(ProduitRequete),
)
def creer_produit(service: Service, corps: Corps) -> Response:
    donnees = valider_produit(corps)
    produit = service.creer(donnees)
    return JsonReponse(produit_en_json(produit), status_code=201)


@routeur.put(
    "/{id}",
    summary="Met a jour un produit (back-office)",
    response_model=ProduitReponse,
    responses=ERREURS,
    openapi_extra=corps_documente(ProduitRequete),
)
def modifier_produit(id: str, service: Service, corps: Corps) -> Response:
    identifiant = lire_identifiant("id", id)
    donnees = valider_produit(corps)
    produit = service.modifier(identifiant, donnees)
    return JsonReponse(produit_en_json(produit))


@routeur.delete(
    "/{id}",
    status_code=204,
    summary="Supprime un produit (back-office)",
    responses={400: ERREURS[400], 404: ERREURS[404], 500: ERREURS[500]},
)
def supprimer_produit(id: str, service: Service) -> Response:
    service.supprimer(lire_identifiant("id", id))
    return Response(status_code=204)


@routeur.post(
    "/{id}/decrement-stock",
    summary="Decremente le stock d'un produit (endpoint interne)",
    response_model=DisponibiliteReponse,
    responses=ERREURS,
    openapi_extra=corps_documente(DecrementRequete),
)
def decrementer_stock(id: str, service: Service, corps: Corps) -> Response:
    identifiant = lire_identifiant("id", id)
    quantite = valider_quantite(corps)
    disponibilite = service.decrementer_stock(identifiant, quantite)
    return JsonReponse(disponibilite_en_json(disponibilite))
