"""Acces a la table `categorie` de `referentiel_db`."""

from typing import Any, Protocol

from psycopg import Connection
from psycopg.rows import DictRow

from catalogue.schemas import Categorie, DonneesCategorie


class DepotCategories(Protocol):
    """Ce dont le service des categories a besoin pour lire et ecrire."""

    def lister(self) -> list[Categorie]: ...

    def identifiant_du_slug(self, slug: str) -> int | None: ...

    def slug_existe(self, slug: str) -> bool: ...

    def existe(self, identifiant: int) -> bool: ...

    def inserer(self, donnees: DonneesCategorie) -> int: ...


def _vers_categorie(ligne: dict[str, Any]) -> Categorie:
    return Categorie(
        id=ligne["id"],
        libelle=ligne["libelle"],
        slug=ligne["slug"],
        parent_id=ligne["parent_id"],
    )


class DepotCategoriesPostgres:
    """Requetes SQL sur les categories, dans la transaction de la requete en cours."""

    def __init__(self, connexion: Connection[DictRow]) -> None:
        self.connexion = connexion

    def lister(self) -> list[Categorie]:
        lignes = self.connexion.execute(
            "SELECT id, libelle, slug, parent_id FROM categorie ORDER BY id ASC"
        ).fetchall()
        return [_vers_categorie(ligne) for ligne in lignes]

    def identifiant_du_slug(self, slug: str) -> int | None:
        ligne = self.connexion.execute(
            "SELECT id FROM categorie WHERE slug = %(slug)s", {"slug": slug}
        ).fetchone()
        return None if ligne is None else int(ligne["id"])

    def slug_existe(self, slug: str) -> bool:
        return self.identifiant_du_slug(slug) is not None

    def existe(self, identifiant: int) -> bool:
        ligne = self.connexion.execute(
            "SELECT 1 AS present FROM categorie WHERE id = %(id)s", {"id": identifiant}
        ).fetchone()
        return ligne is not None

    def inserer(self, donnees: DonneesCategorie) -> int:
        ligne = self.connexion.execute(
            "INSERT INTO categorie (libelle, slug, parent_id) "
            "VALUES (%(libelle)s, %(slug)s, %(parent_id)s) RETURNING id",
            {"libelle": donnees.libelle, "slug": donnees.slug, "parent_id": donnees.parent_id},
        ).fetchone()
        if ligne is None:
            raise RuntimeError("L'insertion n'a pas renvoye d'identifiant")
        return int(ligne["id"])
