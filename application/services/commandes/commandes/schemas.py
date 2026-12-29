"""Forme des reponses de l'API (et modeles decrits dans la documentation OpenAPI)."""

from decimal import Decimal
from typing import Annotated, Any

from pydantic import BaseModel, WithJsonSchema
from semishop_commun.json_io import formater_instant

from commandes import totaux
from commandes.modeles import Commande, Ligne, Paiement

Montant = Annotated[Decimal, WithJsonSchema({"type": "number"})]


class LigneReponse(BaseModel):
    id: int
    produitId: int
    libelleProduit: str
    prixUnitaireHt: Montant
    quantite: int
    totalLigneTtc: Montant


class CommandeReponse(BaseModel):
    reference: str
    statut: str
    montantHt: Montant
    montantTva: Montant
    montantTtc: Montant
    dateCreation: str | None
    dateMaj: str
    lignes: list[LigneReponse]


class PaiementReponse(BaseModel):
    moyen: str
    montantTtc: Montant
    statutPaiement: str
    commande: CommandeReponse


class DetailErreur(BaseModel):
    champ: str
    raison: str


class Erreur(BaseModel):
    code: str
    message: str
    details: list[DetailErreur]


class AjoutLigneRequete(BaseModel):
    produitId: int | None = None
    quantite: int | None = None


class QuantiteRequete(BaseModel):
    quantite: int | None = None


class PaiementRequete(BaseModel):
    moyen: str | None = None


class ChangementStatutRequete(BaseModel):
    statut: str | None = None


def ligne_en_reponse(ligne: Ligne, taux_tva: Decimal) -> dict[str, Any]:
    """Une ligne ; le prix TTC est calcule a l'affichage et n'est pas enregistre."""
    return {
        "id": ligne.id,
        "produitId": ligne.produit_id,
        "libelleProduit": ligne.libelle_produit,
        "prixUnitaireHt": ligne.prix_unitaire_ht,
        "quantite": ligne.quantite,
        "totalLigneTtc": totaux.total_ligne_ttc(ligne.prix_unitaire_ht, ligne.quantite, taux_tva),
    }


def commande_en_reponse(commande: Commande, taux_tva: Decimal) -> dict[str, Any]:
    """Une commande ou un panier, avec ses lignes dans l'ordre de leur id."""
    return {
        "reference": commande.reference,
        "statut": commande.statut,
        "montantHt": commande.montant_ht,
        "montantTva": commande.montant_tva,
        "montantTtc": commande.montant_ttc,
        "dateCreation": (
            formater_instant(commande.date_creation) if commande.date_creation else None
        ),
        "dateMaj": formater_instant(commande.date_maj),
        "lignes": [ligne_en_reponse(ligne, taux_tva) for ligne in commande.lignes],
    }


def paiement_en_reponse(
    paiement: Paiement, commande: Commande, taux_tva: Decimal
) -> dict[str, Any]:
    return {
        "moyen": paiement.moyen,
        "montantTtc": paiement.montant_ttc,
        "statutPaiement": paiement.statut,
        "commande": commande_en_reponse(commande, taux_tva),
    }
