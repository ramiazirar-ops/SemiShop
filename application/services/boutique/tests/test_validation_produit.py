from boutique.vues_admin import FormulaireProduit, corps_produit, valider_produit


def formulaire(**valeurs: str) -> FormulaireProduit:
    base = {"sku": "SKU-1", "libelle": "Portable", "grade": "A", "prixHt": "100", "stock": "3"}
    return FormulaireProduit(**{**base, **valeurs})


def test_formulaire_valide():
    assert valider_produit(formulaire()) == {}


def test_toutes_les_erreurs_ensemble_dans_l_ordre():
    erreurs = valider_produit(formulaire(sku=" ", libelle="", grade="Z", prixHt="", stock="-1"))
    assert list(erreurs) == ["sku", "libelle", "grade", "prixHt", "stock"]
    assert erreurs["sku"] == "Le SKU est obligatoire."
    assert erreurs["libelle"] == "Le libelle est obligatoire."
    assert erreurs["grade"] == "Grade obligatoire (A, B ou C)."
    assert erreurs["prixHt"] == "Prix HT invalide."
    assert erreurs["stock"] == "Stock invalide."


def test_prix_negatif_refuse():
    assert valider_produit(formulaire(prixHt="-1"))["prixHt"] == "Prix HT invalide."


def test_corps_envoye_a_l_api():
    corps = corps_produit(
        formulaire(sku=" S1 ", tauxTva="0.2", garantieMois="12", categorie="2", actif="on")
    )
    assert list(corps) == [
        "sku", "libelle", "description", "grade", "prixHt", "tauxTva",
        "stock", "garantieMois", "categorieId", "actif",
    ]  # fmt: skip
    assert corps["sku"] == "S1"
    assert corps["prixHt"] == 100 and isinstance(corps["prixHt"], int)
    assert corps["tauxTva"] == 0.2
    assert corps["categorieId"] == 2
    assert corps["actif"] is True


def test_case_decochee_donne_actif_faux():
    assert corps_produit(formulaire())["actif"] is False
