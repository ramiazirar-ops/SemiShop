"""Regles metier des produits : recherche, creation, modification, suppression, stock."""

from prometheus_client import Counter
from semishop_commun.erreurs import Detail, ErreurMetier, conflit, introuvable, requete_invalide

from catalogue.config import Parametres
from catalogue.depot_categories import DepotCategories
from catalogue.depot_produits import DepotProduits, vers_disponibilite
from catalogue.schemas import (
    Disponibilite,
    DonneesProduit,
    FicheProduit,
    PageProduits,
    Produit,
    produit_avec_id,
)
from catalogue.validation import GRADES, est_blanc, rogner

STOCK_DECREMENTE = Counter(
    "semishop_stock_decremente", "Nombre de retraits ou remises en stock effectues"
)


def choisir_page(page: int | None) -> int:
    """Numero de page a utiliser : 0 si absent ou negatif."""
    if page is None or page < 0:
        return 0
    return page


def choisir_taille(taille: int | None, parametres: Parametres) -> int:
    """Taille de page a utiliser, bornee par le maximum configure."""
    if taille is None or taille < 1:
        return parametres.page_taille_defaut
    return min(taille, parametres.page_taille_max)


def normaliser_grade(grade: str | None) -> str | None:
    """Grade en majuscules, ou `None` s'il n'y a pas de filtre."""
    if grade is None or est_blanc(grade):
        return None
    propre = rogner(grade).upper()
    if propre not in GRADES:
        raise requete_invalide(
            "VALIDATION",
            "Le grade doit valoir A, B ou C.",
            [Detail("grade", f"valeur={grade}")],
        )
    return propre


def construire_motif(q: str | None) -> str | None:
    """Motif LIKE de la recherche texte, ou `None` s'il n'y a pas de recherche."""
    if q is None or est_blanc(q):
        return None
    return "%" + q.lower() + "%"


def appliquer_valeurs_par_defaut(donnees: DonneesProduit, parametres: Parametres) -> FicheProduit:
    """Complete les champs facultatifs absents du corps."""
    return FicheProduit(
        sku=donnees.sku,
        libelle=donnees.libelle,
        description=donnees.description,
        categorie_id=donnees.categorie_id,
        grade=donnees.grade,
        prix_ht=donnees.prix_ht,
        taux_tva=donnees.taux_tva if donnees.taux_tva is not None else parametres.taux_tva_defaut,
        stock=donnees.stock if donnees.stock is not None else 0,
        actif=donnees.actif if donnees.actif is not None else True,
        garantie_mois=(
            donnees.garantie_mois
            if donnees.garantie_mois is not None
            else parametres.garantie_defaut_mois
        ),
        image_hash=donnees.image_hash,
    )


def produit_introuvable(identifiant: int) -> ErreurMetier:
    return introuvable(
        "PRODUIT_INTROUVABLE", f"Produit introuvable pour l'identifiant {identifiant}."
    )


def calculer_stock_restant(stock: int, quantite: int) -> int:
    """Stock apres retrait (quantite positive) ou remise (quantite negative)."""
    if quantite > 0 and stock < quantite:
        raise conflit(
            "STOCK_INSUFFISANT",
            "Stock insuffisant pour le produit demande.",
            [Detail("quantite", f"disponible={stock}, demande={quantite}")],
        )
    return stock - quantite


class ServiceProduits:
    def __init__(
        self, produits: DepotProduits, categories: DepotCategories, parametres: Parametres
    ) -> None:
        self.produits = produits
        self.categories = categories
        self.parametres = parametres

    def lister(
        self,
        categorie: str | None,
        q: str | None,
        grade: str | None,
        page: int | None,
        taille: int | None,
    ) -> PageProduits:
        numero = choisir_page(page)
        taille_page = choisir_taille(taille, self.parametres)
        grade_filtre = normaliser_grade(grade)
        categorie_id = self._identifiant_categorie(categorie)
        motif = construire_motif(q)
        contenu = self.produits.lister(categorie_id, grade_filtre, motif, taille_page, numero)
        total = self.produits.compter(categorie_id, grade_filtre, motif)
        return PageProduits(contenu=contenu, page=numero, taille=taille_page, total=total)

    def detail(self, identifiant: int) -> Produit:
        produit = self.produits.trouver(identifiant)
        if produit is None:
            raise produit_introuvable(identifiant)
        return produit

    def disponibilite(self, identifiant: int) -> Disponibilite:
        produit = self.detail(identifiant)
        return vers_disponibilite(produit, produit.stock)

    def creer(self, donnees: DonneesProduit) -> Produit:
        self._verifier_sku_libre(donnees.sku)
        self._verifier_categorie(donnees.categorie_id)
        fiche = appliquer_valeurs_par_defaut(donnees, self.parametres)
        identifiant = self.produits.inserer(fiche)
        return produit_avec_id(identifiant, fiche)

    def modifier(self, identifiant: int, donnees: DonneesProduit) -> Produit:
        actuel = self.detail(identifiant)
        if donnees.sku != actuel.sku:
            self._verifier_sku_libre(donnees.sku)
        self._verifier_categorie(donnees.categorie_id)
        fiche = appliquer_valeurs_par_defaut(donnees, self.parametres)
        self.produits.remplacer(identifiant, fiche)
        return produit_avec_id(identifiant, fiche)

    def supprimer(self, identifiant: int) -> None:
        self.detail(identifiant)
        self.produits.supprimer(identifiant)

    def decrementer_stock(self, identifiant: int, quantite: int) -> Disponibilite:
        if quantite == 0:
            raise requete_invalide(
                "VALIDATION",
                "La quantite ne peut pas etre nulle.",
                [Detail("quantite", "valeur=0")],
            )
        produit = self.detail(identifiant)
        nouveau_stock = calculer_stock_restant(produit.stock, quantite)
        self.produits.ecrire_stock(identifiant, nouveau_stock)
        STOCK_DECREMENTE.inc()
        return vers_disponibilite(produit, nouveau_stock)

    def _identifiant_categorie(self, slug: str | None) -> int | None:
        if slug is None or est_blanc(slug):
            return None
        trouve = self.categories.identifiant_du_slug(rogner(slug))
        return -1 if trouve is None else trouve

    def _verifier_sku_libre(self, sku: str) -> None:
        if self.produits.sku_existe(sku):
            raise conflit(
                "SKU_EXISTANT", "Un produit avec ce sku existe deja.", [Detail("sku", sku)]
            )

    def _verifier_categorie(self, categorie_id: int) -> None:
        if not self.categories.existe(categorie_id):
            raise requete_invalide(
                "CATEGORIE_INTROUVABLE",
                "La categorie referencee n'existe pas.",
                [Detail("categorieId", f"valeur={categorie_id}")],
            )
