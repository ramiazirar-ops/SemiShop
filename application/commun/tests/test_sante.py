from collections.abc import Callable

from fastapi import FastAPI
from fastapi.testclient import TestClient

from semishop_commun import config
from semishop_commun.sante import installer_sante


def client(verifier: Callable[[], bool] | None = None, composants: bool = False) -> TestClient:
    app = FastAPI()
    config.definir_service("catalogue")
    installer_sante(app, verifier, avec_composants=composants)
    return TestClient(app)


def test_service_sans_base() -> None:
    c = client()
    for chemin in (
        "/actuator/health",
        "/health",
        "/actuator/health/liveness",
        "/actuator/health/readiness",
    ):
        reponse = c.get(chemin)
        assert reponse.status_code == 200
        assert reponse.content == b'{"status":"UP"}'


def test_base_disponible_avec_composants() -> None:
    reponse = client(lambda: True, composants=True).get("/actuator/health")
    assert reponse.content == b'{"status":"UP","components":{"db":{"status":"UP"}}}'


def test_base_disponible_sans_composants() -> None:
    assert client(lambda: True).get("/actuator/health").content == b'{"status":"UP"}'


def test_panne_de_base() -> None:
    def en_panne() -> bool:
        raise ConnectionError("base injoignable")

    c = client(en_panne)
    assert c.get("/actuator/health").status_code == 503
    assert c.get("/actuator/health").content == b'{"status":"DOWN"}'
    assert c.get("/actuator/health/readiness").status_code == 503
    assert c.get("/actuator/health/liveness").status_code == 200


def test_base_qui_repond_faux() -> None:
    assert client(lambda: False).get("/health").status_code == 503


def test_info() -> None:
    corps = client().get("/actuator/info").json()
    assert corps["app"]["name"] == "SemiShop Catalogue"
    assert corps["app"]["role"] == "referentiel"
    assert corps["app"]["version"]
