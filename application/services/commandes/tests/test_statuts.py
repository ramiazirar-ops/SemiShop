import pytest
from semishop_commun.erreurs import ErreurMetier

from commandes import statuts

AUTORISEES = {
    ("PANIER", "VALIDEE"),
    ("PANIER", "ANNULEE"),
    ("VALIDEE", "PAYEE"),
    ("VALIDEE", "ANNULEE"),
    ("PAYEE", "PREPAREE"),
    ("PAYEE", "ANNULEE"),
    ("PREPAREE", "EXPEDIEE"),
    ("PREPAREE", "ANNULEE"),
    ("EXPEDIEE", "LIVREE"),
}


@pytest.mark.parametrize("courant", statuts.TOUS_LES_STATUTS)
@pytest.mark.parametrize("cible", statuts.TOUS_LES_STATUTS)
def test_les_49_couples(courant: str, cible: str) -> None:
    assert statuts.peut_passer_a(courant, cible) == ((courant, cible) in AUTORISEES)


def test_il_y_a_neuf_transitions() -> None:
    assert len(AUTORISEES) == 9


@pytest.mark.parametrize(
    ("statut", "attendu"),
    [
        ("PANIER", False),
        ("VALIDEE", True),
        ("PAYEE", True),
        ("PREPAREE", True),
        ("EXPEDIEE", True),
        ("LIVREE", True),
        ("ANNULEE", False),
    ],
)
def test_stock_retire(statut: str, attendu: bool) -> None:
    assert statuts.stock_retire(statut) is attendu


def test_lire_statut_accepte_minuscules_et_espaces() -> None:
    assert statuts.lire_statut("  payee ") == "PAYEE"


def test_lire_statut_inconnu() -> None:
    with pytest.raises(ErreurMetier) as erreur:
        statuts.lire_statut("perdue")
    assert erreur.value.statut == 422
    assert erreur.value.code == "STATUT_INCONNU"
    assert erreur.value.message == "Statut inconnu : perdue."
