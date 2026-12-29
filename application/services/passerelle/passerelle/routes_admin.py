"""Routes du back-office, reservees au role GESTIONNAIRE."""

from fastapi import APIRouter, Request
from starlette.responses import Response

from passerelle.modeles_api import (
    REPONSES_ERREUR,
    CategorieReponse,
    CategorieRequete,
    CommandeReponse,
    ProduitReponse,
    ProduitRequete,
    StatutRequete,
    corps_documente,
)
from passerelle.relais import (
    Catalogue,
    Commandes,
    Corps,
    lire_identifiant,
    parametres_requete,
    segment,
)

routeur = APIRouter(prefix="/api/admin", tags=["Back-office"])


@routeur.post(
    "/produits",
    status_code=201,
    response_model=ProduitReponse,
    responses=REPONSES_ERREUR,
    openapi_extra=corps_documente(ProduitRequete),
    summary="Creation d'un produit",
)
def creer_produit(request: Request, corps: Corps, catalogue: Catalogue) -> Response:
    return catalogue.relayer(
        "POST", "/produits", corps=corps, type_contenu=request.headers.get("content-type")
    )


@routeur.put(
    "/produits/{id}",
    response_model=ProduitReponse,
    responses=REPONSES_ERREUR,
    openapi_extra=corps_documente(ProduitRequete),
    summary="Modification d'un produit",
)
def modifier_produit(id: str, request: Request, corps: Corps, catalogue: Catalogue) -> Response:
    return catalogue.relayer(
        "PUT",
        f"/produits/{lire_identifiant(id)}",
        corps=corps,
        type_contenu=request.headers.get("content-type"),
    )


@routeur.delete(
    "/produits/{id}",
    status_code=204,
    responses=REPONSES_ERREUR,
    summary="Suppression d'un produit",
)
def supprimer_produit(id: str, catalogue: Catalogue) -> Response:
    return catalogue.relayer("DELETE", f"/produits/{lire_identifiant(id)}")


@routeur.post(
    "/categories",
    status_code=201,
    response_model=CategorieReponse,
    responses=REPONSES_ERREUR,
    openapi_extra=corps_documente(CategorieRequete),
    summary="Creation d'une categorie",
)
def creer_categorie(request: Request, corps: Corps, catalogue: Catalogue) -> Response:
    return catalogue.relayer(
        "POST", "/categories", corps=corps, type_contenu=request.headers.get("content-type")
    )


@routeur.get(
    "/commandes",
    response_model=list[CommandeReponse],
    responses=REPONSES_ERREUR,
    summary="Liste des commandes",
)
def lister_commandes(request: Request, commandes: Commandes) -> Response:
    return commandes.relayer("GET", "/admin/commandes", parametres=parametres_requete(request))


@routeur.put(
    "/commandes/{reference}/statut",
    response_model=CommandeReponse,
    responses=REPONSES_ERREUR,
    openapi_extra=corps_documente(StatutRequete),
    summary="Changement de statut d'une commande",
)
def changer_statut(
    reference: str, request: Request, corps: Corps, commandes: Commandes
) -> Response:
    return commandes.relayer(
        "PUT",
        f"/admin/commandes/{segment(reference)}/statut",
        corps=corps,
        type_contenu=request.headers.get("content-type"),
    )
