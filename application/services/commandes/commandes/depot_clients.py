"""Acces SQL a la table client."""

from psycopg import Connection
from psycopg.rows import DictRow


class DepotClients:
    def __init__(self, connexion: Connection[DictRow]) -> None:
        self.connexion = connexion

    def existe(self, client_id: int) -> bool:
        ligne = self.connexion.execute(
            "SELECT 1 AS present FROM client WHERE id = %s", (client_id,)
        ).fetchone()
        return ligne is not None
