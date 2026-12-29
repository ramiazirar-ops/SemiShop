"""Depots en memoire : remplacent PostgreSQL dans les tests du service metier."""

from datetime import datetime
from decimal import Decimal

from commandes import statuts
from commandes.modeles import Commande, Paiement


class CommandesEnMemoire:
    def __init__(self) -> None:
        self.commandes: list[Commande] = []
        self.numero = 0
        self.sequence_id = 0
        self.sequence_ligne = 0

    def prochain_numero(self) -> int:
        self.numero += 1
        return self.numero

    def trouver_panier(self, client_id: int) -> Commande | None:
        for c in self.commandes:
            if c.client_id == client_id and c.statut == statuts.PANIER:
                return c
        return None

    def trouver_par_reference(self, reference: str) -> Commande | None:
        for c in self.commandes:
            if c.reference == reference:
                return c
        return None

    def lister_du_client(self, client_id: int) -> list[Commande]:
        return [
            c for c in self.commandes if c.client_id == client_id and c.statut != statuts.PANIER
        ]

    def lister_hors_panier(self) -> list[Commande]:
        return [c for c in self.commandes if c.statut != statuts.PANIER]

    def lister_par_statut(self, statut: str) -> list[Commande]:
        return [c for c in self.commandes if c.statut == statut]

    def creer_panier(self, reference: str, client_id: int, maintenant: datetime) -> Commande:
        self.sequence_id += 1
        commande = Commande(
            self.sequence_id,
            reference,
            client_id,
            statuts.PANIER,
            Decimal(0),
            Decimal(0),
            Decimal(0),
            None,
            maintenant,
        )
        self.commandes.append(commande)
        return commande

    def enregistrer(self, commande: Commande) -> None:
        for ligne in commande.lignes:
            if ligne.id is None:
                self.sequence_ligne += 1
                ligne.id = self.sequence_ligne
        if commande not in self.commandes:
            self.commandes.append(commande)


class ClientsEnMemoire:
    def __init__(self, identifiants: tuple[int, ...] = (1, 2)) -> None:
        self.identifiants = identifiants

    def existe(self, client_id: int) -> bool:
        return client_id in self.identifiants


class PaiementsEnMemoire:
    def __init__(self) -> None:
        self.paiements: list[Paiement] = []

    def enregistrer(self, paiement: Paiement) -> Paiement:
        paiement.id = len(self.paiements) + 1
        self.paiements.append(paiement)
        return paiement
