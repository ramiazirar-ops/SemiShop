"""Routes publiques de lecture du catalogue."""

from fastapi import APIRouter, Request
from starlette.responses import Response

from passerelle.modeles_api import REPONSES_ERREUR, CategorieReponse, PageProduits, ProduitReponse
from passerelle.relais import Catalogue, lire_identifiant, parametres_requete

routeur = APIRouter(prefix="/api/catalogue", tags=["Catalogue"])


@routeur.get(
    "/produits",
    response_model=PageProduits,
    responses=REPONSES_ERREUR,
    summary="Liste des produits",
)
def lister_produits(request: Request, catalogue: Catalogue) -> Response:
    return catalogue.relayer("GET", "/produits", parametres=parametres_requete(request))


@routeur.get(
    "/produits/{id}",
    response_model=ProduitReponse,
    responses=REPONSES_ERREUR,
    summary="Detail d'un produit",
)
def detail_produit(id: str, catalogue: Catalogue) -> Response:
    return catalogue.relayer("GET", f"/produits/{lire_identifiant(id)}")


@routeur.get(
    "/categories",
    response_model=list[CategorieReponse],
    responses=REPONSES_ERREUR,
    summary="Liste des categories",
)
def lister_categories(catalogue: Catalogue) -> Response:
    return catalogue.relayer("GET", "/categories")
