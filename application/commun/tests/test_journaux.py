import json
import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from semishop_commun import journaux
from semishop_commun.erreurs import installer_gestionnaires


def lire(capsys: pytest.CaptureFixture[str]) -> list[dict[str, object]]:
    sortie = capsys.readouterr().out
    return [json.loads(ligne) for ligne in sortie.splitlines() if ligne.strip()]


def test_format_ecs(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SERVICE_NAME", raising=False)
    journaux.configurer_journaux("catalogue")
    logging.getLogger("demo").info("evenement technique")
    ligne = lire(capsys)[-1]
    assert ligne["message"] == "evenement technique"
    assert ligne["log.level"] == "INFO"
    assert ligne["service.name"] == "catalogue"
    assert ligne["ecs.version"] == "8.11.0"
    assert ligne["log.logger"] == "demo"
    assert str(ligne["@timestamp"]).endswith("Z")
    assert len(str(ligne["@timestamp"])) == len("2026-12-04T10:15:30.123Z")


def test_niveau_depuis_variable(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOG_LEVEL", "WARNING")
    journaux.configurer_journaux("catalogue")
    logging.getLogger("demo").info("ignore")
    logging.getLogger("demo").warning("garde")
    assert [ligne["message"] for ligne in lire(capsys)] == ["garde"]


def creer_app() -> FastAPI:
    app = FastAPI()
    installer_gestionnaires(app, "Erreur interne.")
    app.add_middleware(journaux.JournalAcces)

    @app.get("/produits")
    def produits() -> dict[str, str | None]:
        logging.getLogger("service").info("dans la requete")
        return {"trace": journaux.identifiant_trace()}

    @app.get("/panne")
    def panne() -> None:
        raise RuntimeError("detail technique")

    return app


def test_une_ligne_par_requete_avec_trace_recue(capsys: pytest.CaptureFixture[str]) -> None:
    journaux.configurer_journaux("catalogue")
    client = TestClient(creer_app())
    reponse = client.get("/produits", headers={"X-Request-Id": "abc-123"})
    assert reponse.json() == {"trace": "abc-123"}
    lignes = lire(capsys)
    interne = next(ligne for ligne in lignes if ligne["message"] == "dans la requete")
    assert interne["trace.id"] == "abc-123"
    acces = [ligne for ligne in lignes if ligne["log.logger"] == "acces"]
    assert len(acces) == 1
    assert acces[0]["message"] == "requete traitee"
    assert acces[0]["http.request.method"] == "GET"
    assert acces[0]["url.path"] == "/produits"
    assert acces[0]["http.response.status_code"] == 200
    assert isinstance(acces[0]["event.duration"], int)
    assert acces[0]["trace.id"] == "abc-123"


def test_trace_generee_sans_en_tete(capsys: pytest.CaptureFixture[str]) -> None:
    journaux.configurer_journaux("catalogue")
    reponse = TestClient(creer_app()).get("/produits")
    genere = reponse.json()["trace"]
    assert genere and len(genere) >= 16
    assert journaux.identifiant_trace() is None


def test_erreur_inattendue_journalisee_avec_pile(capsys: pytest.CaptureFixture[str]) -> None:
    journaux.configurer_journaux("catalogue")
    client = TestClient(creer_app(), raise_server_exceptions=False)
    assert client.get("/panne").status_code == 500
    lignes = lire(capsys)
    erreurs = [ligne for ligne in lignes if ligne["log.level"] == "ERROR"]
    assert any("error.stack_trace" in ligne for ligne in erreurs)
    acces = next(ligne for ligne in lignes if ligne["log.logger"] == "acces")
    assert acces["http.response.status_code"] == 500


def test_erreur_inattendue_porte_la_trace_recue(capsys: pytest.CaptureFixture[str]) -> None:
    journaux.configurer_journaux("catalogue")
    client = TestClient(creer_app(), raise_server_exceptions=False)
    assert client.get("/panne", headers={"X-Request-Id": "trace-777"}).status_code == 500
    lignes = lire(capsys)
    erreur = next(ligne for ligne in lignes if ligne["message"] == "erreur inattendue")
    assert erreur["trace.id"] == "trace-777"
    acces = next(ligne for ligne in lignes if ligne["log.logger"] == "acces")
    assert acces["trace.id"] == "trace-777"


def test_erreur_inattendue_porte_la_trace_generee(capsys: pytest.CaptureFixture[str]) -> None:
    journaux.configurer_journaux("catalogue")
    client = TestClient(creer_app(), raise_server_exceptions=False)
    assert client.get("/panne").status_code == 500
    lignes = lire(capsys)
    erreur = next(ligne for ligne in lignes if ligne["message"] == "erreur inattendue")
    acces = next(ligne for ligne in lignes if ligne["log.logger"] == "acces")
    assert len(str(erreur["trace.id"])) >= 16
    assert erreur["trace.id"] == acces["trace.id"]


def test_erreur_hors_requete_sans_trace(capsys: pytest.CaptureFixture[str]) -> None:
    journaux.configurer_journaux("catalogue")
    logging.getLogger("erreurs").error("evenement isole")
    assert "trace.id" not in lire(capsys)[-1]


def test_clients_http_en_avertissement() -> None:
    journaux.configurer_journaux("catalogue")
    for nom in ("httpx", "httpcore"):
        assert logging.getLogger(nom).level == logging.WARNING
        assert not logging.getLogger(nom).isEnabledFor(logging.INFO)
