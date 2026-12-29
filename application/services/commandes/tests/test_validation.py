from collections.abc import Callable
from decimal import Decimal
from typing import Any

import pytest
from semishop_commun.erreurs import Detail, ErreurMetier

from commandes import validation


def erreur_de(fonction: Callable[..., Any], *arguments: Any) -> ErreurMetier:
    with pytest.raises(ErreurMetier) as erreur:
        fonction(*arguments)
    return erreur.value


def test_en_tete_absent_ou_vide() -> None:
    assert validation.lire_en_tete_client(None) is None
    assert validation.lire_en_tete_client("  ") is None


def test_en_tete_numerique() -> None:
    assert validation.lire_en_tete_client(" 12 ") == 12


def test_en_tete_non_numerique() -> None:
    erreur = erreur_de(validation.lire_en_tete_client, "abc")
    assert (erreur.statut, erreur.code) == (400, "REQUETE_INVALIDE")
    assert erreur.message == "Requete mal formee."


def test_client_par_defaut() -> None:
    assert validation.resoudre_client(None, 1) == 1
    assert validation.resoudre_client(7, 1) == 7


def test_client_requis_sans_defaut() -> None:
    erreur = erreur_de(validation.resoudre_client, None, None)
    assert (erreur.statut, erreur.code) == (400, "CLIENT_ID_REQUIS")
    assert erreur.message == "L'en-tete X-Client-Id est requis."


@pytest.mark.parametrize("octets", [b"", b"  ", b"{", b"[1]", b"null", b"12"])
def test_corps_illisible(octets: bytes) -> None:
    erreur = erreur_de(validation.lire_corps, octets)
    assert (erreur.statut, erreur.code) == (400, "REQUETE_INVALIDE")


def test_ajout_ligne_valide() -> None:
    corps = validation.lire_corps(b'{"produitId": 3, "quantite": 2, "autre": true}')
    demande = validation.valider_ajout_ligne(corps)
    assert (demande.produit_id, demande.quantite) == (3, 2)


def test_nombres_en_texte_ou_a_virgule() -> None:
    corps = validation.lire_corps(b'{"produitId": "3", "quantite": 2.9}')
    demande = validation.valider_ajout_ligne(corps)
    assert (demande.produit_id, demande.quantite) == (3, 2)


def test_ajout_ligne_champs_absents() -> None:
    erreur = erreur_de(validation.valider_ajout_ligne, {})
    assert (erreur.statut, erreur.code, erreur.message) == (400, "VALIDATION", "Requete invalide.")
    assert erreur.details == [
        Detail("produitId", "produitId est obligatoire"),
        Detail("quantite", "quantite est obligatoire"),
    ]


def test_quantite_inferieure_a_un() -> None:
    erreur = erreur_de(validation.valider_quantite, {"quantite": 0})
    assert erreur.details == [Detail("quantite", "quantite doit etre >= 1")]


def test_type_incompatible() -> None:
    erreur = erreur_de(validation.valider_quantite, {"quantite": "beaucoup"})
    assert erreur.code == "REQUETE_INVALIDE"
    erreur = erreur_de(validation.valider_quantite, {"quantite": True})
    assert erreur.code == "REQUETE_INVALIDE"
    erreur = erreur_de(validation.valider_quantite, {"quantite": 3_000_000_000})
    assert erreur.code == "REQUETE_INVALIDE"


def test_texte_obligatoire() -> None:
    assert validation.valider_texte_obligatoire({"moyen": " CB "}, "moyen") == " CB "
    erreur = erreur_de(validation.valider_texte_obligatoire, {"moyen": "  "}, "moyen")
    assert erreur.details == [Detail("moyen", "moyen est obligatoire")]
    erreur = erreur_de(validation.valider_texte_obligatoire, {}, "statut")
    assert erreur.details == [Detail("statut", "statut est obligatoire")]


def test_decimal_dans_le_corps() -> None:
    assert validation.lire_corps(b'{"a": 1.50}')["a"] == Decimal("1.50")
