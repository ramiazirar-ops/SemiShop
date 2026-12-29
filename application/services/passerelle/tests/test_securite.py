import pytest

from passerelle.jwt_service import Identite
from passerelle.securite import Acces, acces_requis, extraire_jeton, refus


def identite(role: str) -> Identite:
    return Identite("a@exemple.test", role, 1, "jti", 0)


@pytest.mark.parametrize(
    ("methode", "chemin", "attendu"),
    [
        ("POST", "/api/auth/login", Acces.PUBLIC),
        ("GET", "/api/auth/login", Acces.AUTHENTIFIE),
        ("GET", "/api/catalogue/produits", Acces.PUBLIC),
        ("GET", "/api/catalogue", Acces.PUBLIC),
        ("POST", "/api/catalogue/produits", Acces.AUTHENTIFIE),
        ("GET", "/api/admin/commandes", Acces.GESTIONNAIRE),
        ("DELETE", "/api/admin/produits/3", Acces.GESTIONNAIRE),
        ("GET", "/api/administration", Acces.AUTHENTIFIE),
        ("GET", "/api/panier", Acces.AUTHENTIFIE),
        ("GET", "/api/inconnue", Acces.AUTHENTIFIE),
    ],
)
def test_niveau_d_acces_par_route(methode: str, chemin: str, attendu: Acces) -> None:
    assert acces_requis(methode, chemin) is attendu


def test_une_route_publique_ne_refuse_personne() -> None:
    assert refus(Acces.PUBLIC, None) is None


def test_un_anonyme_est_refuse_avec_401() -> None:
    erreur = refus(Acces.AUTHENTIFIE, None)
    assert erreur is not None
    assert (erreur.statut, erreur.code) == (401, "NON_AUTHENTIFIE")
    assert erreur.message == "Authentification requise."


def test_un_client_est_refuse_avec_403_sur_le_back_office() -> None:
    erreur = refus(Acces.GESTIONNAIRE, identite("CLIENT"))
    assert erreur is not None
    assert (erreur.statut, erreur.code) == (403, "ACCES_REFUSE")
    assert erreur.message == "Vous n'avez pas les droits requis."


def test_un_gestionnaire_passe_partout() -> None:
    assert refus(Acces.GESTIONNAIRE, identite("GESTIONNAIRE")) is None
    assert refus(Acces.AUTHENTIFIE, identite("GESTIONNAIRE")) is None


def test_extraction_du_jeton() -> None:
    assert extraire_jeton("Bearer abc") == "abc"
    assert extraire_jeton("bearer abc") is None
    assert extraire_jeton("Basic abc") is None
    assert extraire_jeton(None) is None
