from fastapi import FastAPI
from fastapi.testclient import TestClient

from semishop_commun.metriques import installer_metriques


def creer_app() -> FastAPI:
    app = FastAPI()
    installer_metriques(app, "catalogue")

    @app.get("/produits/{identifiant}")
    def produit(identifiant: int) -> dict[str, int]:
        return {"id": identifiant}

    return app


def test_exposition_et_modele_de_route() -> None:
    client = TestClient(creer_app())
    client.get("/produits/7")
    client.get("/produits/8")
    client.get("/nulle-part")
    texte = client.get("/actuator/prometheus").text
    assert "http_server_requests_seconds_bucket" in texte
    assert (
        'http_server_requests_seconds_count{application="catalogue",method="GET",'
        'outcome="SUCCESS",status="200",uri="/produits/{identifiant}"}'
    ) in texte
    assert 'outcome="CLIENT_ERROR",status="404",uri="NOT_FOUND"' in texte
    assert "/produits/7" not in texte


def test_alias_metrics_et_type_de_contenu() -> None:
    client = TestClient(creer_app())
    reponse = client.get("/metrics")
    assert reponse.status_code == 200
    assert reponse.headers["content-type"].startswith("text/plain")


def test_installation_repetee_dans_le_meme_processus() -> None:
    creer_app()
    creer_app()
