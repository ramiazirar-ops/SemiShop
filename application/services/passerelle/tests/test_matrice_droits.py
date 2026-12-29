"""Matrice des droits de la section 2.3 : chaque route relayee, pour chaque type d'appelant."""

import hashlib

import jwt
import pytest
from starlette.testclient import TestClient

from tests.conftest import entete

CORPS = b'{"a":1}'

# (methode, chemin, qui peut appeler : "public", "authentifie" ou "gestionnaire")
ROUTES = [
    ("POST", "/api/auth/login", "public"),
    ("GET", "/api/auth/me", "authentifie"),
    ("POST", "/api/auth/logout", "authentifie"),
    ("GET", "/api/catalogue/produits", "public"),
    ("GET", "/api/catalogue/produits/1", "public"),
    ("GET", "/api/catalogue/categories", "public"),
    ("GET", "/api/panier", "authentifie"),
    ("POST", "/api/panier/lignes", "authentifie"),
    ("PUT", "/api/panier/lignes/1", "authentifie"),
    ("DELETE", "/api/panier/lignes/1", "authentifie"),
    ("POST", "/api/commandes", "authentifie"),
    ("GET", "/api/commandes", "authentifie"),
    ("GET", "/api/commandes/NS-2026-000001", "authentifie"),
    ("POST", "/api/commandes/NS-2026-000001/paiement", "authentifie"),
    ("POST", "/api/admin/produits", "gestionnaire"),
    ("PUT", "/api/admin/produits/1", "gestionnaire"),
    ("DELETE", "/api/admin/produits/1", "gestionnaire"),
    ("POST", "/api/admin/categories", "gestionnaire"),
    ("GET", "/api/admin/commandes", "gestionnaire"),
    ("PUT", "/api/admin/commandes/NS-2026-000001/statut", "gestionnaire"),
]


def appeler(client: TestClient, methode: str, chemin: str, jeton: str | None) -> int:
    en_tetes = {"content-type": "application/json"}
    if jeton:
        en_tetes.update(entete(jeton))
    reponse = client.request(methode, chemin, headers=en_tetes, content=CORPS)
    return reponse.status_code


@pytest.mark.parametrize(("methode", "chemin", "niveau"), ROUTES)
def test_visiteur_anonyme(client: TestClient, methode: str, chemin: str, niveau: str) -> None:
    statut = appeler(client, methode, chemin, None)
    if niveau == "public":
        assert statut not in (401, 403)
    else:
        assert statut == 401


@pytest.mark.parametrize(("methode", "chemin", "niveau"), ROUTES)
def test_client(
    client: TestClient, jeton_client: str, methode: str, chemin: str, niveau: str
) -> None:
    statut = appeler(client, methode, chemin, jeton_client)
    if niveau == "gestionnaire":
        assert statut == 403
    else:
        assert statut not in (401, 403)


@pytest.mark.parametrize(("methode", "chemin", "niveau"), ROUTES)
def test_gestionnaire(
    client: TestClient, jeton_gestionnaire: str, methode: str, chemin: str, niveau: str
) -> None:
    statut = appeler(client, methode, chemin, jeton_gestionnaire)
    assert statut not in (401, 403)


def test_le_message_de_refus_d_un_client_sur_le_back_office(
    client: TestClient, jeton_client: str
) -> None:
    reponse = client.get("/api/admin/commandes", headers=entete(jeton_client))
    assert reponse.status_code == 403
    assert reponse.json() == {
        "code": "ACCES_REFUSE",
        "message": "Vous n'avez pas les droits requis.",
        "details": [],
    }


def test_un_jeton_invalide_rend_la_requete_anonyme(client: TestClient) -> None:
    reponse = client.get("/api/panier", headers={"Authorization": "Bearer n-importe-quoi"})
    assert reponse.status_code == 401
    assert (
        client.get(
            "/api/catalogue/produits", headers={"Authorization": "Bearer n-importe-quoi"}
        ).status_code
        == 200
    )


def test_le_mot_bearer_est_sensible_a_la_casse(client: TestClient, jeton_client: str) -> None:
    reponse = client.get("/api/panier", headers={"Authorization": f"bearer {jeton_client}"})
    assert reponse.status_code == 401


def test_un_anonyme_sur_une_route_inconnue_de_l_api_recoit_401(client: TestClient) -> None:
    assert client.get("/api/inconnue").status_code == 401


def test_une_route_inconnue_pour_un_utilisateur_autorise_recoit_404(
    client: TestClient, jeton_client: str
) -> None:
    reponse = client.get("/api/inconnue", headers=entete(jeton_client))
    assert reponse.status_code == 404
    assert set(reponse.json()) == {"timestamp", "status", "error", "path"}
    assert reponse.json()["path"] == "/api/inconnue"


def test_une_methode_non_autorisee_recoit_405(client: TestClient, jeton_client: str) -> None:
    reponse = client.post("/api/catalogue/produits", headers=entete(jeton_client))
    assert reponse.status_code == 405
    assert reponse.json()["error"] == "Method Not Allowed"


def test_un_jeton_expire_rend_la_requete_anonyme(client: TestClient) -> None:
    cle = hashlib.sha256(b"secret-de-test-passerelle").digest()
    jeton = jwt.encode(
        {"sub": "client.un@exemple.test", "role": "CLIENT", "clientId": 1, "exp": 1000},
        cle,
        algorithm="HS256",
    )
    assert client.get("/api/panier", headers=entete(jeton)).status_code == 401
