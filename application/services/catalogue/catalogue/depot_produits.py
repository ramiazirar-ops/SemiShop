"""Acces a la table `produit` de `referentiel_db`."""

from datetime import UTC, datetime
from typing import Any, Protocol

from psycopg import Connection
from psycopg.rows import DictRow

from catalogue.schemas import Disponibilite, FicheProduit, Produit

SELECTION_FILTREE = (
    "SELECT id, sku, libelle, description, categorie_id, grade, prix_ht, taux_tva, "
    "stock, actif, garantie_mois, image_hash FROM produit "
    "WHERE (%(categorie)s::bigint IS NULL OR categorie_id = %(categorie)s::bigint) "
    "AND (%(grade)s::text IS NULL OR grade = %(grade)s::text) "
    "AND (%(motif)s::text IS NULL "
    "OR lower(libelle) LIKE %(motif)s::text OR lower(description) LIKE %(motif)s::text) "
    "ORDER BY id ASC LIMIT %(taille)s OFFSET %(decalage)s"
)

COMPTAGE_FILTRE = (
    "SELECT count(*) AS total FROM produit "
    "WHERE (%(categorie)s::bigint IS NULL OR categorie_id = %(categorie)s::bigint) "
    "AND (%(grade)s::text IS NULL OR grade = %(grade)s::text) "
    "AND (%(motif)s::text IS NULL "
    "OR lower(libelle) LIKE %(motif)s::text OR lower(description) LIKE %(motif)s::text)"
)


class DepotProduits(Protocol):
    """Ce dont le service des produits a besoin pour lire et ecrire."""

    def lister(
        self, categorie_id: int | None, grade: str | None, motif: str | None, taille: int, page: int
    ) -> list[Produit]: ...

    def compter(self, categorie_id: int | None, grade: str | None, motif: str | None) -> int: ...

    def trouver(self, identifiant: int) -> Produit | None: ...

    def sku_existe(self, sku: str) -> bool: ...

    def inserer(self, fiche: FicheProduit) -> int: ...

    def remplacer(self, identifiant: int, fiche: FicheProduit) -> None: ...

    def supprimer(self, identifiant: int) -> None: ...

    def ecrire_stock(self, identifiant: int, stock: int) -> None: ...


def _vers_produit(ligne: dict[str, Any]) -> Produit:
    return Produit(
        id=ligne["id"],
        sku=ligne["sku"],
        libelle=ligne["libelle"],
        description=ligne["description"],
        categorie_id=ligne["categorie_id"],
        grade=ligne["grade"],
        prix_ht=ligne["prix_ht"],
        taux_tva=ligne["taux_tva"],
        stock=ligne["stock"],
        actif=ligne["actif"],
        garantie_mois=ligne["garantie_mois"],
        image_hash=ligne["image_hash"],
    )


def vers_disponibilite(produit: Produit, stock: int) -> Disponibilite:
    """Disponibilite d'un produit pour un niveau de stock donne."""
    return Disponibilite(
        id=produit.id,
        libelle=produit.libelle,
        stock=stock,
        prix_ht=produit.prix_ht,
        taux_tva=produit.taux_tva,
        actif=produit.actif,
    )


def _valeurs(fiche: FicheProduit) -> dict[str, Any]:
    return {
        "sku": fiche.sku,
        "libelle": fiche.libelle,
        "description": fiche.description,
        "categorie_id": fiche.categorie_id,
        "grade": fiche.grade,
        "prix_ht": fiche.prix_ht,
        "taux_tva": fiche.taux_tva,
        "stock": fiche.stock,
        "actif": fiche.actif,
        "garantie_mois": fiche.garantie_mois,
        "image_hash": fiche.image_hash,
    }


class DepotProduitsPostgres:
    """Requetes SQL sur les produits, dans la transaction de la requete en cours."""

    def __init__(self, connexion: Connection[DictRow]) -> None:
        self.connexion = connexion

    def lister(
        self, categorie_id: int | None, grade: str | None, motif: str | None, taille: int, page: int
    ) -> list[Produit]:
        parametres = {
            "categorie": categorie_id,
            "grade": grade,
            "motif": motif,
            "taille": taille,
            "decalage": page * taille,
        }
        lignes = self.connexion.execute(SELECTION_FILTREE, parametres).fetchall()
        return [_vers_produit(ligne) for ligne in lignes]

    def compter(self, categorie_id: int | None, grade: str | None, motif: str | None) -> int:
        parametres = {"categorie": categorie_id, "grade": grade, "motif": motif}
        ligne = self.connexion.execute(COMPTAGE_FILTRE, parametres).fetchone()
        return 0 if ligne is None else int(ligne["total"])

    def trouver(self, identifiant: int) -> Produit | None:
        ligne = self.connexion.execute(
            "SELECT id, sku, libelle, description, categorie_id, grade, prix_ht, taux_tva, "
            "stock, actif, garantie_mois, image_hash FROM produit WHERE id = %(id)s",
            {"id": identifiant},
        ).fetchone()
        return None if ligne is None else _vers_produit(ligne)

    def sku_existe(self, sku: str) -> bool:
        ligne = self.connexion.execute(
            "SELECT 1 AS present FROM produit WHERE sku = %(sku)s", {"sku": sku}
        ).fetchone()
        return ligne is not None

    def inserer(self, fiche: FicheProduit) -> int:
        parametres = _valeurs(fiche)
        parametres["date_ajout"] = datetime.now(UTC).replace(tzinfo=None)
        ligne = self.connexion.execute(
            "INSERT INTO produit (sku, libelle, description, categorie_id, grade, prix_ht, "
            "taux_tva, stock, actif, garantie_mois, date_ajout, image_hash) "
            "VALUES (%(sku)s, %(libelle)s, %(description)s, %(categorie_id)s, %(grade)s, "
            "%(prix_ht)s, %(taux_tva)s, %(stock)s, %(actif)s, %(garantie_mois)s, "
            "%(date_ajout)s, %(image_hash)s) RETURNING id",
            parametres,
        ).fetchone()
        if ligne is None:
            raise RuntimeError("L'insertion n'a pas renvoye d'identifiant")
        return int(ligne["id"])

    def remplacer(self, identifiant: int, fiche: FicheProduit) -> None:
        parametres = _valeurs(fiche)
        parametres["id"] = identifiant
        self.connexion.execute(
            "UPDATE produit SET sku = %(sku)s, libelle = %(libelle)s, "
            "description = %(description)s, categorie_id = %(categorie_id)s, "
            "grade = %(grade)s, prix_ht = %(prix_ht)s, taux_tva = %(taux_tva)s, "
            "stock = %(stock)s, actif = %(actif)s, garantie_mois = %(garantie_mois)s, "
            "image_hash = %(image_hash)s WHERE id = %(id)s",
            parametres,
        )

    def supprimer(self, identifiant: int) -> None:
        self.connexion.execute("DELETE FROM produit WHERE id = %(id)s", {"id": identifiant})

    def ecrire_stock(self, identifiant: int, stock: int) -> None:
        self.connexion.execute(
            "UPDATE produit SET stock = %(stock)s WHERE id = %(id)s",
            {"stock": stock, "id": identifiant},
        )
