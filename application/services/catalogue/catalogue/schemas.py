"""Objets echanges par le service : donnees metier, corps JSON et modeles de documentation."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from pydantic import BaseModel

# ---------------------------------------------------------------------------
# Donnees metier
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ProduitSaisi:
    """Corps d'une creation ou d'une modification de produit, tel que lu (rien n'est controle)."""

    sku: str | None
    libelle: str | None
    description: str | None
    categorie_id: int | None
    grade: str | None
    prix_ht: Decimal | None
    taux_tva: Decimal | None
    stock: int | None
    actif: bool | None
    garantie_mois: int | None
    image_hash: str | None


@dataclass(frozen=True)
class DonneesProduit:
    """Corps d'un produit apres controle : les champs obligatoires sont renseignes."""

    sku: str
    libelle: str
    description: str | None
    categorie_id: int
    grade: str
    prix_ht: Decimal
    taux_tva: Decimal | None
    stock: int | None
    actif: bool | None
    garantie_mois: int | None
    image_hash: str | None


@dataclass(frozen=True)
class FicheProduit:
    """Contenu complet d'un produit, valeurs par defaut appliquees, sans identifiant."""

    sku: str
    libelle: str
    description: str | None
    categorie_id: int
    grade: str
    prix_ht: Decimal
    taux_tva: Decimal
    stock: int
    actif: bool
    garantie_mois: int
    image_hash: str | None


@dataclass(frozen=True)
class Produit(FicheProduit):
    """Produit du catalogue."""

    id: int


@dataclass(frozen=True)
class Disponibilite:
    """Ce que les commandes ont besoin de savoir d'un produit."""

    id: int
    libelle: str
    stock: int
    prix_ht: Decimal
    taux_tva: Decimal
    actif: bool


@dataclass(frozen=True)
class PageProduits:
    """Une page de resultats de recherche."""

    contenu: list[Produit]
    page: int
    taille: int
    total: int


@dataclass(frozen=True)
class DonneesCategorie:
    """Corps d'une creation de categorie apres controle."""

    libelle: str
    slug: str
    parent_id: int | None


@dataclass(frozen=True)
class CategorieSaisie:
    """Corps d'une creation de categorie, tel que lu."""

    libelle: str | None
    slug: str | None
    parent_id: int | None


@dataclass(frozen=True)
class Categorie:
    """Categorie du catalogue."""

    id: int
    libelle: str
    slug: str
    parent_id: int | None


def produit_avec_id(identifiant: int, fiche: FicheProduit) -> Produit:
    """Produit portant l'identifiant donne et le contenu de la fiche."""
    return Produit(
        sku=fiche.sku,
        libelle=fiche.libelle,
        description=fiche.description,
        categorie_id=fiche.categorie_id,
        grade=fiche.grade,
        prix_ht=fiche.prix_ht,
        taux_tva=fiche.taux_tva,
        stock=fiche.stock,
        actif=fiche.actif,
        garantie_mois=fiche.garantie_mois,
        image_hash=fiche.image_hash,
        id=identifiant,
    )


# ---------------------------------------------------------------------------
# Corps JSON des reponses (l'ordre des cles est celui du contrat)
# ---------------------------------------------------------------------------


def produit_en_json(produit: Produit) -> dict[str, Any]:
    return {
        "id": produit.id,
        "sku": produit.sku,
        "libelle": produit.libelle,
        "description": produit.description,
        "categorieId": produit.categorie_id,
        "grade": produit.grade,
        "prixHt": produit.prix_ht,
        "tauxTva": produit.taux_tva,
        "stock": produit.stock,
        "actif": produit.actif,
        "garantieMois": produit.garantie_mois,
        "imageHash": produit.image_hash,
    }


def disponibilite_en_json(disponibilite: Disponibilite) -> dict[str, Any]:
    return {
        "id": disponibilite.id,
        "libelle": disponibilite.libelle,
        "stock": disponibilite.stock,
        "prixHt": disponibilite.prix_ht,
        "tauxTva": disponibilite.taux_tva,
        "actif": disponibilite.actif,
    }


def page_en_json(page: PageProduits) -> dict[str, Any]:
    return {
        "contenu": [produit_en_json(produit) for produit in page.contenu],
        "page": page.page,
        "taille": page.taille,
        "total": page.total,
    }


def categorie_en_json(categorie: Categorie) -> dict[str, Any]:
    return {
        "id": categorie.id,
        "libelle": categorie.libelle,
        "slug": categorie.slug,
        "parentId": categorie.parent_id,
    }


# ---------------------------------------------------------------------------
# Modeles de documentation (OpenAPI) : ils decrivent l'API, ils ne servent pas a la valider
# ---------------------------------------------------------------------------


class DetailErreur(BaseModel):
    champ: str
    raison: str


class Erreur(BaseModel):
    code: str
    message: str
    details: list[DetailErreur]


class ProduitReponse(BaseModel):
    id: int
    sku: str
    libelle: str
    description: str | None
    categorieId: int
    grade: str
    prixHt: Decimal
    tauxTva: Decimal
    stock: int
    actif: bool
    garantieMois: int
    imageHash: str | None


class DisponibiliteReponse(BaseModel):
    id: int
    libelle: str
    stock: int
    prixHt: Decimal
    tauxTva: Decimal
    actif: bool


class PageReponse(BaseModel):
    contenu: list[ProduitReponse]
    page: int
    taille: int
    total: int


class CategorieReponse(BaseModel):
    id: int
    libelle: str
    slug: str
    parentId: int | None


class ProduitRequete(BaseModel):
    sku: str
    libelle: str
    description: str | None = None
    categorieId: int
    grade: str
    prixHt: Decimal
    tauxTva: Decimal | None = None
    stock: int | None = None
    actif: bool | None = None
    garantieMois: int | None = None
    imageHash: str | None = None


class CategorieRequete(BaseModel):
    libelle: str
    slug: str
    parentId: int | None = None


class DecrementRequete(BaseModel):
    quantite: int


def corps_documente(modele: type[BaseModel]) -> dict[str, Any]:
    """Description OpenAPI d'un corps de requete JSON obligatoire."""
    return {
        "requestBody": {
            "required": True,
            "content": {"application/json": {"schema": modele.model_json_schema()}},
        }
    }
