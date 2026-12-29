"""Modeles de requete et de reponse decrits dans /v3/api-docs (documentation de l'API exposee)."""

from decimal import Decimal
from typing import Any

from pydantic import BaseModel


class Detail(BaseModel):
    champ: str
    raison: str


class Erreur(BaseModel):
    code: str
    message: str
    details: list[Detail]


class ConnexionRequete(BaseModel):
    email: str
    password: str


class ConnexionReponse(BaseModel):
    token: str
    role: str


class MoiReponse(BaseModel):
    email: str
    role: str
    clientId: int
    nom: str
    prenom: str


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


class PageProduits(BaseModel):
    contenu: list[ProduitReponse]
    page: int
    taille: int
    total: int


class CategorieRequete(BaseModel):
    libelle: str
    slug: str
    parentId: int | None = None


class CategorieReponse(BaseModel):
    id: int
    libelle: str
    slug: str
    parentId: int | None


class LigneRequete(BaseModel):
    produitId: int
    quantite: int


class QuantiteRequete(BaseModel):
    quantite: int


class PaiementRequete(BaseModel):
    moyen: str


class StatutRequete(BaseModel):
    statut: str


class LigneReponse(BaseModel):
    id: int
    produitId: int
    libelleProduit: str
    prixUnitaireHt: Decimal
    quantite: int
    totalLigneTtc: Decimal


class CommandeReponse(BaseModel):
    reference: str
    statut: str
    montantHt: Decimal
    montantTva: Decimal
    montantTtc: Decimal
    dateCreation: str | None
    dateMaj: str
    lignes: list[LigneReponse]


class PaiementReponse(BaseModel):
    moyen: str
    montantTtc: Decimal
    statutPaiement: str
    commande: CommandeReponse


REPONSES_ERREUR: dict[int | str, dict[str, Any]] = {
    code: {"model": Erreur, "description": description}
    for code, description in (
        (400, "Requete invalide"),
        (401, "Authentification requise"),
        (403, "Droits insuffisants"),
        (404, "Ressource introuvable"),
        (409, "Conflit"),
        (422, "Regle metier non respectee"),
        (500, "Erreur interne"),
        (503, "Service indisponible"),
    )
}


def corps_documente(modele: type[BaseModel]) -> dict[str, Any]:
    """Description du corps JSON attendu, sans que FastAPI lise ni valide le corps."""
    schema = modele.model_json_schema()
    return {
        "requestBody": {
            "required": True,
            "content": {"application/json": {"schema": schema}},
        }
    }
