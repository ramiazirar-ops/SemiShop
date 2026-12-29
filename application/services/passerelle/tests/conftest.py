import json
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from passerelle.config import Configuration, lire_configuration
from passerelle.main import creer_application
from passerelle.utilisateurs import hacher_mot_de_passe
from tests.fausses_api import FausseApi

SECRET_TEST = "secret-de-test-passerelle"
MOT_DE_PASSE_CLIENT = "mdp-client-test"
MOT_DE_PASSE_GESTIONNAIRE = "mdp-gestion-test"
EN_TETE_JSON = {"content-type": "application/json"}


def ecrire_comptes(fichier: Path) -> None:
    comptes = [
        {
            "email": "client.un@exemple.test",
            "role": "CLIENT",
            "clientId": 1,
            "nom": "NomUn",
            "prenom": "PrenomUn",
            "motDePasse": hacher_mot_de_passe(MOT_DE_PASSE_CLIENT, n=1024),
        },
        {
            "email": "client.deux@exemple.test",
            "role": "CLIENT",
            "clientId": 2,
            "nom": "NomDeux",
            "prenom": "PrenomDeux",
            "motDePasse": hacher_mot_de_passe(MOT_DE_PASSE_CLIENT, n=1024),
        },
        {
            "email": "gestionnaire@exemple.test",
            "role": "GESTIONNAIRE",
            "clientId": 999999,
            "nom": "NomGestion",
            "prenom": "PrenomGestion",
            "motDePasse": hacher_mot_de_passe(MOT_DE_PASSE_GESTIONNAIRE, n=1024),
        },
    ]
    fichier.write_text(json.dumps(comptes), encoding="utf-8")


@pytest.fixture
def configuration(tmp_path: Path) -> Configuration:
    fichier = tmp_path / "utilisateurs.json"
    ecrire_comptes(fichier)
    return replace(
        lire_configuration(),
        secret_jwt=SECRET_TEST,
        fichier_utilisateurs=fichier,
        fichier_utilisateurs_charge=tmp_path / "absent.json",
        debit_moyen=100000,
        debit_rafale=100000,
    )


@pytest.fixture
def fausse_api() -> FausseApi:
    return FausseApi()


@pytest.fixture
def client(configuration: Configuration, fausse_api: FausseApi) -> Iterator[TestClient]:
    application = creer_application(configuration, fausse_api.clients())
    with TestClient(application) as c:
        yield c


def obtenir_jeton(client: TestClient, email: str, mot_de_passe: str) -> str:
    reponse = client.post("/api/auth/login", json={"email": email, "password": mot_de_passe})
    assert reponse.status_code == 200
    return str(reponse.json()["token"])


@pytest.fixture
def jeton_client(client: TestClient) -> str:
    return obtenir_jeton(client, "client.un@exemple.test", MOT_DE_PASSE_CLIENT)


@pytest.fixture
def jeton_gestionnaire(client: TestClient) -> str:
    return obtenir_jeton(client, "gestionnaire@exemple.test", MOT_DE_PASSE_GESTIONNAIRE)


def entete(jeton: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {jeton}"}
