"""Regles metier des categories."""

from semishop_commun.erreurs import Detail, conflit, requete_invalide

from catalogue.depot_categories import DepotCategories
from catalogue.schemas import Categorie, DonneesCategorie


class ServiceCategories:
    def __init__(self, categories: DepotCategories) -> None:
        self.categories = categories

    def lister(self) -> list[Categorie]:
        return self.categories.lister()

    def creer(self, donnees: DonneesCategorie) -> Categorie:
        if self.categories.slug_existe(donnees.slug):
            raise conflit(
                "SLUG_EXISTANT",
                "Une categorie avec ce slug existe deja.",
                [Detail("slug", donnees.slug)],
            )
        parent = donnees.parent_id
        if parent is not None and not self.categories.existe(parent):
            raise requete_invalide(
                "PARENT_INTROUVABLE",
                "La categorie parente referencee n'existe pas.",
                [Detail("parentId", f"valeur={parent}")],
            )
        identifiant = self.categories.inserer(donnees)
        return Categorie(
            id=identifiant, libelle=donnees.libelle, slug=donnees.slug, parent_id=parent
        )
