import httpx

from semishop_commun import journaux
from semishop_commun.http_client import _propager_trace, client_http


def test_delais_en_secondes() -> None:
    client = client_http("http://catalogue:8081", 2000, 10000)
    assert client.timeout.connect == 2.0
    assert client.timeout.read == 10.0
    assert str(client.base_url).startswith("http://catalogue:8081")


def test_le_client_porte_le_crochet_de_propagation() -> None:
    client = client_http("http://catalogue:8081", 2000, 10000)
    assert _propager_trace in client.event_hooks["request"]


def test_la_trace_est_propagee_si_absente() -> None:
    jeton = journaux._trace_courante.set("trace-42")
    try:
        sans = httpx.Request("GET", "http://catalogue:8081/produits/1")
        _propager_trace(sans)
        avec = httpx.Request("GET", "http://x/", headers={"X-Request-Id": "explicite"})
        _propager_trace(avec)
    finally:
        journaux._trace_courante.reset(jeton)
    hors = httpx.Request("GET", "http://x/")
    _propager_trace(hors)
    assert sans.headers["X-Request-Id"] == "trace-42"
    assert avec.headers["X-Request-Id"] == "explicite"
    assert "X-Request-Id" not in hors.headers


def test_un_cookie_recu_n_est_pas_renvoye_a_la_requete_suivante() -> None:
    client = client_http("http://boutique:8084", 2000, 10000)
    premiere = client.build_request("POST", "/connexion")
    reponse = httpx.Response(
        303,
        headers=[("set-cookie", "semishop_token=abc; Path=/"), ("location", "/")],
        request=premiere,
    )
    client.cookies.extract_cookies(reponse)
    suivante = client.build_request("GET", "/mes-commandes")
    assert len(client.cookies.jar) == 0
    assert "cookie" not in suivante.headers


def test_le_cookie_fourni_par_l_appelant_est_transmis() -> None:
    client = client_http("http://boutique:8084", 2000, 10000)
    requete = client.build_request("GET", "/panier", headers={"cookie": "semishop_token=xyz"})
    assert requete.headers["cookie"] == "semishop_token=xyz"
