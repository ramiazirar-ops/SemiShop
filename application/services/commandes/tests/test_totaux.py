from decimal import Decimal

from commandes import totaux
from commandes.modeles import Ligne

TAUX = Decimal("0.200")


def ligne(prix: str, quantite: int) -> Ligne:
    return Ligne(1, 1, "Article", Decimal(prix), quantite)


def test_total_ligne_ttc_arrondi_a_la_moitie_superieure() -> None:
    assert totaux.total_ligne_ttc(Decimal("10.02"), 1, TAUX) == Decimal("12.02")
    assert totaux.total_ligne_ttc(Decimal("1.13"), 1, TAUX) == Decimal("1.36")


def test_total_ligne_ttc_echelle_deux() -> None:
    assert str(totaux.total_ligne_ttc(Decimal("549.00"), 2, TAUX)) == "1317.60"


def test_totaux_deux_lignes_de_10_02() -> None:
    resultat = totaux.calculer([ligne("10.02", 1), ligne("10.02", 1)], TAUX)
    assert resultat.montant_ht == Decimal("20.04")
    assert resultat.montant_tva == Decimal("4.01")
    assert resultat.montant_ttc == Decimal("24.05")


def test_totaux_deux_lignes_de_1_13() -> None:
    resultat = totaux.calculer([ligne("1.13", 1), ligne("1.13", 1)], TAUX)
    assert resultat.montant_ht == Decimal("2.26")
    assert resultat.montant_tva == Decimal("0.45")
    assert resultat.montant_ttc == Decimal("2.71")


def test_totaux_sans_ligne() -> None:
    resultat = totaux.calculer([], TAUX)
    assert str(resultat.montant_ht) == "0.00"
    assert str(resultat.montant_ttc) == "0.00"


def test_les_montants_sont_des_decimaux() -> None:
    resultat = totaux.calculer([ligne("549.00", 3)], TAUX)
    assert isinstance(resultat.montant_ht, Decimal)
    assert resultat.montant_ttc == Decimal("1976.40")
