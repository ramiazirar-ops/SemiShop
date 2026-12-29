from starlette.testclient import TestClient

from tests.conftest import entete
from tests.fausses_api import FausseApi


def test_une_page_est_relayee_vers_la_boutique(client: TestClient, fausse_api: FausseApi) -> None:
    reponse = client.get("/catalogue?page=2")
    assert reponse.status_code == 200
    assert reponse.content == b"<html>boutique</html>"
    requete = fausse_api.derniere("boutique")
    assert requete.url.path == "/catalogue"
    assert requete.url.query == b"page=2"


def test_seuls_quatre_en_tetes_de_reponse_sont_conserves(client: TestClient) -> None:
    reponse = client.get("/")
    assert reponse.headers["content-type"] == "text/html; charset=utf-8"
    assert reponse.headers["cache-control"] == "no-store"
    assert reponse.headers.get_list("set-cookie") == [
        "semishop_token=a; Path=/",
        "semishop_role=CLIENT; Path=/",
    ]
    assert "x-interne" not in reponse.headers


def test_une_redirection_est_conservee(client: TestClient) -> None:
    reponse = client.get("/ailleurs", follow_redirects=False)
    assert reponse.status_code == 302
    assert reponse.headers["location"] == "/catalogue"


def test_la_boutique_recoit_l_adresse_du_client(client: TestClient, fausse_api: FausseApi) -> None:
    client.get("/", headers={"X-Forwarded-For": "203.0.113.9, 10.0.0.1"})
    assert fausse_api.derniere("boutique").headers["x-forwarded-for"] == "203.0.113.9"
    client.get("/")
    assert fausse_api.derniere("boutique").headers["x-forwarded-for"] == "testclient"


def test_l_en_tete_host_n_est_pas_transmis(client: TestClient, fausse_api: FausseApi) -> None:
    client.get("/", headers={"Host": "semishop.localhost"})
    assert fausse_api.derniere("boutique").headers["host"] == "boutique"


def test_le_corps_d_un_formulaire_est_transmis(client: TestClient) -> None:
    reponse = client.post("/echo", content=b"a=1&b=2", headers={"content-type": "text/plain"})
    assert reponse.content == b"a=1&b=2"


def test_boutique_injoignable(client: TestClient, fausse_api: FausseApi) -> None:
    fausse_api.panne = True
    reponse = client.get("/")
    assert reponse.status_code == 502
    assert reponse.content == b"Bad Gateway"
    assert reponse.headers["content-type"] == "text/plain"


def test_les_chemins_de_la_passerelle_ne_vont_pas_a_la_boutique(
    client: TestClient, fausse_api: FausseApi, jeton_client: str
) -> None:
    client.get("/actuator/inconnu")
    client.get("/swagger-ui/index.html")
    client.get("/api/inconnue", headers=entete(jeton_client))
    assert "boutique" not in fausse_api.services_appeles()
