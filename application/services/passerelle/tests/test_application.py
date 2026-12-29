import dataclasses

import pytest
from starlette.testclient import TestClient

from passerelle.config import Configuration, lire_configuration
from passerelle.main import creer_application
from tests.conftest import entete
from tests.fausses_api import FausseApi


def test_sante_et_info(client: TestClient) -> None:
    assert client.get("/actuator/health").json() == {"status": "UP"}
    assert client.get("/health").json() == {"status": "UP"}
    assert client.get("/actuator/info").json()["app"]["role"] == "passerelle"


def test_metriques_publiques(client: TestClient) -> None:
    reponse = client.get("/actuator/prometheus")
    assert reponse.status_code == 200
    assert client.get("/metrics").status_code == 200


def test_la_documentation_decrit_toutes_les_routes_relayees(client: TestClient) -> None:
    reponse = client.get("/v3/api-docs")
    assert reponse.status_code == 200
    contenu = reponse.json()
    assert contenu["info"]["title"] == "SemiShop Passerelle"
    chemins = contenu["paths"]
    assert "/api/catalogue/produits" in chemins
    assert "/api/admin/commandes/{reference}/statut" in chemins
    assert "post" in chemins["/api/auth/login"]
    assert "Erreur" in contenu["components"]["schemas"]
    assert client.get("/swagger-ui.html").status_code == 200


def test_le_refus_de_demarrer_avec_le_secret_par_defaut_hors_developpement(
    configuration: Configuration, monkeypatch: pytest.MonkeyPatch
) -> None:
    defaut = dataclasses.replace(configuration, secret_jwt=lire_configuration().secret_jwt)
    monkeypatch.setenv("SEMISHOP_PROFILE", "prod")
    with pytest.raises(RuntimeError, match="JWT_SECRET utilise la valeur de developpement"):
        creer_application(defaut, FausseApi().clients())


def test_secret_personnalise_accepte_hors_developpement(
    configuration: Configuration, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SEMISHOP_PROFILE", "prod")
    application = creer_application(configuration, FausseApi().clients())
    with TestClient(application) as client:
        reponse = client.post(
            "/api/auth/login", json={"email": "client.un@exemple.test", "password": "x"}
        )
    assert reponse.status_code == 401


def test_hors_developpement_aucun_compte(
    configuration: Configuration, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SEMISHOP_PROFILE", "prod")
    application = creer_application(configuration, FausseApi().clients())
    with TestClient(application) as client:
        reponse = client.post(
            "/api/auth/login",
            json={"email": "client.un@exemple.test", "password": "mdp-client-test"},
        )
    assert reponse.status_code == 401


def test_cors_repond_aux_requetes_de_pre_verification(client: TestClient) -> None:
    reponse = client.options(
        "/api/panier",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )
    assert reponse.status_code == 200
    assert reponse.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert reponse.headers["access-control-allow-credentials"] == "true"
    assert reponse.headers["access-control-max-age"] == "600"


def test_cors_refuse_une_origine_inconnue(client: TestClient) -> None:
    reponse = client.options(
        "/api/panier",
        headers={"Origin": "http://autre.test", "Access-Control-Request-Method": "GET"},
    )
    assert reponse.status_code == 400


def test_limitation_de_debit_par_adresse(configuration: Configuration) -> None:
    serree = dataclasses.replace(configuration, debit_moyen=1, debit_rafale=3)
    application = creer_application(serree, FausseApi().clients())
    with TestClient(application) as client:
        statuts = [client.get("/api/catalogue/categories").status_code for _ in range(5)]
        assert statuts[:3] == [200, 200, 200]
        assert statuts[3:] == [429, 429]
        refus = client.get("/api/catalogue/categories")
        assert refus.content == b"Too Many Requests"
        assert refus.headers["content-type"] == "text/plain"
        autre = client.get("/api/catalogue/categories", headers={"X-Forwarded-For": "198.51.100.7"})
        assert autre.status_code == 200


def test_la_limitation_ne_concerne_que_l_api(configuration: Configuration) -> None:
    serree = dataclasses.replace(configuration, debit_moyen=1, debit_rafale=1)
    application = creer_application(serree, FausseApi().clients())
    with TestClient(application) as client:
        assert all(client.get("/actuator/health").status_code == 200 for _ in range(5))
        assert all(client.get("/").status_code == 200 for _ in range(5))


def test_les_seuils_de_limitation_viennent_de_l_environnement(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RATE_LIMIT_AVERAGE", "7")
    monkeypatch.setenv("RATE_LIMIT_BURST", "9")
    configuration = lire_configuration()
    assert (configuration.debit_moyen, configuration.debit_rafale) == (7, 9)


def test_jeton_d_un_autre_service_ignore(client: TestClient) -> None:
    assert client.get("/api/panier", headers=entete("a.b.c")).status_code == 401
