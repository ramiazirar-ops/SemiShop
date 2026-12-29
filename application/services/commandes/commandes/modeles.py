"""Objets metier du service : lignes, commandes, paiements et disponibilite d'un produit."""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal


@dataclass
class Ligne:
    """Ligne d'une commande ; le libelle et le prix sont ceux du moment de l'ajout."""

    id: int | None
    produit_id: int
    libelle_produit: str
    prix_unitaire_ht: Decimal
    quantite: int


@dataclass
class Commande:
    """Commande, ou panier lorsque son statut vaut PANIER."""

    id: int | None
    reference: str
    client_id: int
    statut: str
    montant_ht: Decimal
    montant_tva: Decimal
    montant_ttc: Decimal
    date_creation: datetime | None
    date_maj: datetime
    lignes: list[Ligne] = field(default_factory=list)

    def ligne_par_produit(self, produit_id: int) -> Ligne | None:
        for ligne in self.lignes:
            if ligne.produit_id == produit_id:
                return ligne
        return None

    def ligne_par_id(self, ligne_id: int) -> Ligne | None:
        for ligne in self.lignes:
            if ligne.id is not None and ligne.id == ligne_id:
                return ligne
        return None


@dataclass
class Paiement:
    """Paiement enregistre pour une commande."""

    id: int | None
    commande_id: int
    moyen: str
    montant_ttc: Decimal
    statut: str


@dataclass(frozen=True)
class Disponibilite:
    """Reponse du catalogue sur un produit : prix courant et stock."""

    id: int
    libelle: str
    prix_ht: Decimal
    taux_tva: Decimal
    stock: int
    actif: bool

    @property
    def achetable(self) -> bool:
        return self.actif and self.stock > 0
