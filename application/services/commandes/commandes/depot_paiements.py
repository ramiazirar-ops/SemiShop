"""Acces SQL a la table paiement."""

from psycopg import Connection
from psycopg.rows import DictRow

from commandes.modeles import Paiement


class DepotPaiements:
    def __init__(self, connexion: Connection[DictRow]) -> None:
        self.connexion = connexion

    def enregistrer(self, paiement: Paiement) -> Paiement:
        ligne = self.connexion.execute(
            "INSERT INTO paiement (commande_id, moyen, montant_ttc, statut) "
            "VALUES (%s, %s, %s, %s) RETURNING id",
            (paiement.commande_id, paiement.moyen, paiement.montant_ttc, paiement.statut),
        ).fetchone()
        assert ligne is not None
        paiement.id = ligne["id"]
        return paiement
