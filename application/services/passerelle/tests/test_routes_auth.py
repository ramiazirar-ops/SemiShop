import pytest
from starlette.testclient import TestClient

from tests.conftest import (
    MOT_DE_PASSE_CLIENT,
    MOT_DE_PASSE_GESTIONNAIRE,
    entete,
    obtenir_jeton,
)

URL = "/api/auth/login"


def test_connexion_d_un_client(client: TestClient) -> None:
    reponse = client.post(
        URL, json={"email": "client.un@exemple.test", "password": MOT_DE_PASSE_CLIENT}
    )
    assert reponse.status_code == 200
    assert reponse.headers["content-type"] == "application/json"
    corps = reponse.json()
    assert list(corps) == ["token", "role"]
    assert corps["role"] == "CLIENT"


def test_connexion_d_un_gestionnaire(client: TestClient) -> None:
    reponse = client.post(
        URL, json={"email": "gestionnaire@exemple.test", "password": MOT_DE_PASSE_GESTIONNAIRE}
    )
    assert reponse.json()["role"] == "GESTIONNAIRE"


def test_adresse_sans_casse_mot_de_passe_avec_casse(client: TestClient) -> None:
    bon = client.post(
        URL, json={"email": "CLIENT.UN@exemple.TEST", "password": MOT_DE_PASSE_CLIENT}
    )
    mauvais = client.post(
        URL, json={"email": "client.un@exemple.test", "password": MOT_DE_PASSE_CLIENT.upper()}
    )
    assert bon.status_code == 200
    assert mauvais.status_code == 401


def test_identifiants_incorrects(client: TestClient) -> None:
    inconnu = client.post(URL, json={"email": "personne@exemple.test", "password": "x"})
    faux = client.post(URL, json={"email": "client.un@exemple.test", "password": "x"})
    attendu = {
        "code": "IDENTIFIANTS_INVALIDES",
        "message": "Identifiants invalides.",
        "details": [],
    }
    assert inconnu.status_code == faux.status_code == 401
    assert inconnu.json() == faux.json() == attendu


def test_validation_des_champs_vides(client: TestClient) -> None:
    reponse = client.post(URL, json={"email": "", "password": ""})
    assert reponse.status_code == 400
    assert reponse.json() == {
        "code": "VALIDATION",
        "message": "Requete invalide.",
        "details": [
            {"champ": "email", "raison": "must not be blank"},
            {"champ": "password", "raison": "must not be blank"},
        ],
    }


def test_validation_de_la_forme_du_courriel(client: TestClient) -> None:
    reponse = client.post(URL, json={"email": "pas-un-courriel", "password": "x"})
    assert reponse.status_code == 400
    assert reponse.json()["details"] == [
        {"champ": "email", "raison": "must be a well-formed email address"}
    ]


def test_champs_absents(client: TestClient) -> None:
    reponse = client.post(URL, json={})
    assert [d["champ"] for d in reponse.json()["details"]] == ["email", "password"]


@pytest.mark.parametrize("corps", [b"", b"pas du json", b"[]", b"null", b'{"email":["a"]}'])
def test_corps_illisible(client: TestClient, corps: bytes) -> None:
    reponse = client.post(URL, content=corps, headers={"content-type": "application/json"})
    assert reponse.status_code == 400
    assert reponse.json() == {
        "code": "REQUETE_INVALIDE",
        "message": "Corps de requete illisible.",
        "details": [],
    }


def test_profil_d_un_compte_connu(client: TestClient, jeton_client: str) -> None:
    reponse = client.get("/api/auth/me", headers=entete(jeton_client))
    assert reponse.status_code == 200
    assert reponse.json() == {
        "email": "client.un@exemple.test",
        "role": "CLIENT",
        "clientId": 1,
        "nom": "NomUn",
        "prenom": "PrenomUn",
    }


def test_profil_d_un_gestionnaire(client: TestClient, jeton_gestionnaire: str) -> None:
    corps = client.get("/api/auth/me", headers=entete(jeton_gestionnaire)).json()
    assert corps["clientId"] == 999999
    assert corps["role"] == "GESTIONNAIRE"


def test_profil_sans_jeton(client: TestClient) -> None:
    reponse = client.get("/api/auth/me")
    assert reponse.status_code == 401
    assert reponse.json()["code"] == "NON_AUTHENTIFIE"


def test_le_jeton_est_revoque_par_la_deconnexion(client: TestClient) -> None:
    jeton = obtenir_jeton(client, "client.un@exemple.test", MOT_DE_PASSE_CLIENT)
    deconnexion = client.post("/api/auth/logout", headers=entete(jeton))
    assert deconnexion.status_code == 204
    assert deconnexion.content == b""
    apres = client.get("/api/auth/me", headers=entete(jeton))
    assert apres.status_code == 401


def test_la_deconnexion_ne_touche_pas_les_autres_jetons(client: TestClient) -> None:
    premier = obtenir_jeton(client, "client.un@exemple.test", MOT_DE_PASSE_CLIENT)
    second = obtenir_jeton(client, "client.un@exemple.test", MOT_DE_PASSE_CLIENT)
    client.post("/api/auth/logout", headers=entete(premier))
    assert client.get("/api/auth/me", headers=entete(second)).status_code == 200


def test_deconnexion_sans_jeton(client: TestClient) -> None:
    assert client.post("/api/auth/logout").status_code == 401
