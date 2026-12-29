"""Calcul des montants d'une commande, en Decimal."""

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from commandes.modeles import Ligne

UN_CENTIME = Decimal("0.01")


@dataclass(frozen=True)
class Totaux:
    montant_ht: Decimal
    montant_tva: Decimal
    montant_ttc: Decimal


def arrondir(montant: Decimal) -> Decimal:
    """Arrondit a 2 decimales, la moitie vers le haut."""
    return montant.quantize(UN_CENTIME, rounding=ROUND_HALF_UP)


def total_ligne_ttc(prix_unitaire_ht: Decimal, quantite: int, taux_tva: Decimal) -> Decimal:
    """Prix TTC d'une ligne : prix HT x quantite x (1 + taux)."""
    ht = prix_unitaire_ht * quantite
    return arrondir(ht * (1 + taux_tva))


def calculer(lignes: Iterable[Ligne], taux_tva: Decimal) -> Totaux:
    """Montants HT, TVA et TTC d'une commande, arrondis chacun a 2 decimales."""
    ht = Decimal(0)
    for ligne in lignes:
        ht += ligne.prix_unitaire_ht * ligne.quantite
    tva = ht * taux_tva
    ttc = ht + tva
    return Totaux(arrondir(ht), arrondir(tva), arrondir(ttc))
