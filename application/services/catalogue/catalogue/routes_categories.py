"""Routes HTTP des categories."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response
from semishop_commun.base import Connexion
from semishop_commun.json_io import JsonReponse

from catalogue.depot_categories import DepotCategoriesPostgres
from catalogue.routes_produits import ERREURS, lire_corps
from catalogue.schemas import (
    CategorieReponse,
    CategorieRequete,
    categorie_en_json,
    corps_documente,
)
from catalogue.service_categories import ServiceCategories
from catalogue.validation import valider_categorie

routeur = APIRouter(prefix="/categories", tags=["categories"])


def fournir_service(connexion: Connexion) -> ServiceCategories:
    return ServiceCategories(DepotCategoriesPostgres(connexion))


Service = Annotated[ServiceCategories, Depends(fournir_service)]


@routeur.get(
    "",
    summary="Liste des categories",
    response_model=list[CategorieReponse],
    responses={500: ERREURS[500]},
)
def lister_categories(service: Service) -> Response:
    categories = service.lister()
    return JsonReponse([categorie_en_json(categorie) for categorie in categories])


@routeur.post(
    "",
    status_code=201,
    summary="Cree une categorie (back-office)",
    response_model=CategorieReponse,
    responses={400: ERREURS[400], 409: ERREURS[409], 500: ERREURS[500]},
    openapi_extra=corps_documente(CategorieRequete),
)
def creer_categorie(service: Service, corps: Annotated[bytes, Depends(lire_corps)]) -> Response:
    donnees = valider_categorie(corps)
    categorie = service.creer(donnees)
    return JsonReponse(categorie_en_json(categorie), status_code=201)
