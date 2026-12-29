from collections.abc import Callable
from decimal import Decimal

import pytest
from semishop_commun.erreurs import ErreurMetier

from catalogue.config import Parametres
from catalogue.schemas import DonneesProduit
from catalogue.service_produits import (
    ServiceProduits,
    calculer_stock_restant,
    choisir_page,
    choisir_taille,
    construire_motif,
    normaliser_grade,
)
from tests.doubles import DepotCategoriesMemoire, DepotProduitsMemoire


def service(
    produits: DepotProduitsMemoire, categories: DepotCategoriesMemoire, parametres: Parametres
) -> ServiceProduits:
    return ServiceProduits(produits, categories, parametres)


def donnees(
    sku: str = "NEW-1",
    categorie_id: int = 1,
    stock: int | None = None,
) -> DonneesProduit:
    return DonneesProduit(
        sku=sku,
        libelle="Nouveau",
        description=None,
        categorie_id=categorie_id,
        grade="B",
        prix_ht=Decimal("12.5"),
        taux_tva=None,
        stock=stock,
        actif=None,
        garantie_mois=None,
        image_hash=None,
    )


def erreur(appel: Callable[[], object]) -> ErreurMetier:
    with pytest.raises(ErreurMetier) as exc:
        appel()
    return exc.value


def test_pagination_par_defaut(parametres: Parametres) -> None:
    assert choisir_page(None) == 0
    assert choisir_page(-4) == 0
    assert choisir_page(3) == 3
    assert choisir_taille(None, parametres) == 20
    assert choisir_taille(0, parametres) == 20
    assert choisir_taille(5, parametres) == 5
    assert choisir_taille(500, parametres) == 100


def test_grade_normalise() -> None:
    assert normaliser_grade(None) is None
    assert normaliser_grade("  ") is None
    assert normaliser_grade(" b ") == "B"
    err = erreur(lambda: normaliser_grade("z"))
    assert err.statut == 400
    assert err.message == "Le grade doit valoir A, B ou C."
    assert (err.details[0].champ, err.details[0].raison) == ("grade", "valeur=z")


def test_motif() -> None:
    assert construire_motif(None) is None
    assert construire_motif("   ") is None
    assert construire_motif(" Dell ") == "% dell %"


def test_liste_filtre_et_pagine(
    produits: DepotProduitsMemoire, categories: DepotCategoriesMemoire, parametres: Parametres
) -> None:
    s = service(produits, categories, parametres)
    page = s.lister(None, None, None, None, None)
    assert (page.page, page.taille, page.total, len(page.contenu)) == (0, 20, 3, 3)
    page = s.lister("portables", None, None, 1, 1)
    assert (page.page, page.taille, page.total) == (1, 1, 2)
    assert [p.id for p in page.contenu] == [2]
    assert s.lister("inconnue", None, None, None, None).contenu == []
    assert produits.dernier_filtre is not None and produits.dernier_filtre[0] == -1
    assert [p.id for p in s.lister(None, "ecran", None, None, None).contenu] == [3]
    assert [p.id for p in s.lister(None, None, "c", None, None).contenu] == [3]
    vide = s.lister(None, None, None, 9, 5)
    assert vide.contenu == [] and vide.page == 9 and vide.total == 3


def test_detail_et_disponibilite(
    produits: DepotProduitsMemoire, categories: DepotCategoriesMemoire, parametres: Parametres
) -> None:
    s = service(produits, categories, parametres)
    assert s.detail(1).sku == "TST-0001"
    assert s.disponibilite(2).stock == 0
    err = erreur(lambda: s.detail(99))
    assert (err.statut, err.code) == (404, "PRODUIT_INTROUVABLE")
    assert err.message == "Produit introuvable pour l'identifiant 99."


def test_creation_valeurs_par_defaut(
    produits: DepotProduitsMemoire, categories: DepotCategoriesMemoire, parametres: Parametres
) -> None:
    cree = service(produits, categories, parametres).creer(donnees())
    assert cree.id == 4
    assert cree.taux_tva == Decimal("0.200") and str(cree.taux_tva) == "0.200"
    assert (cree.stock, cree.actif, cree.garantie_mois) == (0, True, 12)
    assert cree.image_hash is None and cree.prix_ht == Decimal("12.5")


def test_creation_erreurs(
    produits: DepotProduitsMemoire, categories: DepotCategoriesMemoire, parametres: Parametres
) -> None:
    s = service(produits, categories, parametres)
    err = erreur(lambda: s.creer(donnees(sku="TST-0001", categorie_id=99)))
    assert (err.statut, err.code) == (409, "SKU_EXISTANT")
    assert err.message == "Un produit avec ce sku existe deja."
    assert [(d.champ, d.raison) for d in err.details] == [("sku", "TST-0001")]
    err = erreur(lambda: s.creer(donnees(categorie_id=99)))
    assert (err.statut, err.code) == (400, "CATEGORIE_INTROUVABLE")
    assert err.message == "La categorie referencee n'existe pas."
    assert [(d.champ, d.raison) for d in err.details] == [("categorieId", "valeur=99")]


def test_modification(
    produits: DepotProduitsMemoire, categories: DepotCategoriesMemoire, parametres: Parametres
) -> None:
    s = service(produits, categories, parametres)
    modifie = s.modifier(1, donnees(sku="TST-0001", stock=7))
    assert modifie.id == 1 and modifie.stock == 7
    assert erreur(lambda: s.modifier(99, donnees())).code == "PRODUIT_INTROUVABLE"
    assert erreur(lambda: s.modifier(1, donnees(sku="TST-0002"))).code == "SKU_EXISTANT"
    assert erreur(lambda: s.modifier(1, donnees(sku="TST-0001", categorie_id=9))).code == (
        "CATEGORIE_INTROUVABLE"
    )


def test_suppression(
    produits: DepotProduitsMemoire, categories: DepotCategoriesMemoire, parametres: Parametres
) -> None:
    s = service(produits, categories, parametres)
    s.supprimer(3)
    assert produits.trouver(3) is None
    assert erreur(lambda: s.supprimer(3)).code == "PRODUIT_INTROUVABLE"


def test_retrait_de_stock(
    produits: DepotProduitsMemoire, categories: DepotCategoriesMemoire, parametres: Parametres
) -> None:
    s = service(produits, categories, parametres)
    dispo = s.decrementer_stock(1, 2)
    assert dispo.stock == 3
    assert produits.ecritures_stock == [(1, 3)]
    assert s.decrementer_stock(1, -4).stock == 7


def test_retrait_de_stock_refuse(
    produits: DepotProduitsMemoire, categories: DepotCategoriesMemoire, parametres: Parametres
) -> None:
    s = service(produits, categories, parametres)
    err = erreur(lambda: s.decrementer_stock(1, 0))
    assert (err.statut, err.code, err.message) == (
        400,
        "VALIDATION",
        "La quantite ne peut pas etre nulle.",
    )
    assert err.details[0].raison == "valeur=0"
    assert erreur(lambda: s.decrementer_stock(99, 0)).code == "VALIDATION"
    assert erreur(lambda: s.decrementer_stock(99, 1)).code == "PRODUIT_INTROUVABLE"
    err = erreur(lambda: s.decrementer_stock(1, 6))
    assert (err.statut, err.code) == (409, "STOCK_INSUFFISANT")
    assert err.message == "Stock insuffisant pour le produit demande."
    assert err.details[0].raison == "disponible=5, demande=6"
    assert produits.ecritures_stock == []


def test_calcul_du_stock_restant() -> None:
    assert calculer_stock_restant(5, 5) == 0
    assert calculer_stock_restant(0, -3) == 3
