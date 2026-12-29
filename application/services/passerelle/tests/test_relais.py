from starlette.testclient import TestClient

from tests.conftest import entete
from tests.fausses_api import COMMANDE, PRODUIT, FausseApi


def test_la_liste_est_relayee_octet_par_octet(client: TestClient) -> None:
    reponse = client.get("/api/catalogue/produits")
    assert reponse.status_code == 200
    assert reponse.content == b'{"contenu":[' + PRODUIT + b'],"page":0,  "taille":20,"total":1}\n'
    assert reponse.headers["content-type"] == "application/json"


def test_seul_le_type_de_contenu_aval_est_transmis(client: TestClient) -> None:
    reponse = client.get("/api/catalogue/produits/1")
    assert reponse.content == PRODUIT
    assert "x-aval" not in reponse.headers


def test_les_parametres_de_requete_sont_relayes_avec_leurs_valeurs_multiples(
    client: TestClient, fausse_api: FausseApi
) -> None:
    client.get("/api/catalogue/produits?q=ecran&grade=A&grade=B&page=2")
    requete = fausse_api.derniere("catalogue")
    assert requete.url.path == "/produits"
    assert requete.url.params.multi_items() == [
        ("q", "ecran"),
        ("grade", "A"),
        ("grade", "B"),
        ("page", "2"),
    ]


def test_le_statut_et_le_corps_d_erreur_aval_sont_inchanges(
    client: TestClient, jeton_client: str
) -> None:
    reponse = client.post(
        "/api/panier/lignes",
        content=b'{"produitId":1,"quantite":409}',
        headers={**entete(jeton_client), "content-type": "application/json"},
    )
    assert reponse.status_code == 409
    assert reponse.content == (
        b'{"code":"STOCK_INSUFFISANT","message":"Stock insuffisant.","details":[]}'
    )


def test_le_corps_est_transmis_sans_modification(
    client: TestClient, jeton_gestionnaire: str, fausse_api: FausseApi
) -> None:
    corps = b'{ "sku" : "A",\n  "prixHt": 12.50 }'
    reponse = client.post(
        "/api/admin/produits",
        content=corps,
        headers={**entete(jeton_gestionnaire), "content-type": "application/json"},
    )
    assert reponse.status_code == 201
    assert fausse_api.derniere("catalogue").content == corps


def test_le_type_de_contenu_du_client_est_transmis(
    client: TestClient, jeton_gestionnaire: str, fausse_api: FausseApi
) -> None:
    client.post(
        "/api/admin/categories",
        content=b"x",
        headers={**entete(jeton_gestionnaire), "content-type": "text/plain"},
    )
    assert fausse_api.derniere("catalogue").headers["content-type"] == "text/plain"


def test_sans_corps_aucun_corps_n_est_transmis(
    client: TestClient, jeton_client: str, fausse_api: FausseApi
) -> None:
    client.post("/api/commandes", headers=entete(jeton_client))
    requete = fausse_api.derniere("commandes")
    assert requete.content == b""
    assert "content-type" not in requete.headers


def test_l_identifiant_client_vient_du_jeton(
    client: TestClient, jeton_client: str, fausse_api: FausseApi
) -> None:
    client.get("/api/panier", headers={**entete(jeton_client), "X-Client-Id": "42"})
    assert fausse_api.derniere("commandes").headers["x-client-id"] == "1"


def test_le_gestionnaire_est_identifie_par_son_numero(
    client: TestClient, jeton_gestionnaire: str, fausse_api: FausseApi
) -> None:
    client.get("/api/panier", headers=entete(jeton_gestionnaire))
    assert fausse_api.derniere("commandes").headers["x-client-id"] == "999999"


def test_le_back_office_n_ajoute_pas_d_identifiant_client(
    client: TestClient, jeton_gestionnaire: str, fausse_api: FausseApi
) -> None:
    client.get("/api/admin/commandes?statut=PAYEE", headers=entete(jeton_gestionnaire))
    requete = fausse_api.derniere("commandes")
    assert requete.url.path == "/admin/commandes"
    assert requete.url.params["statut"] == "PAYEE"
    assert "x-client-id" not in requete.headers


def test_les_chemins_aval(client: TestClient, jeton_client: str, fausse_api: FausseApi) -> None:
    en_tetes = entete(jeton_client)
    client.get("/api/commandes/NS-2026-000001", headers=en_tetes)
    client.post("/api/commandes/NS-2026-000001/paiement", content=b"{}", headers=en_tetes)
    client.put("/api/panier/lignes/7", content=b"{}", headers=en_tetes)
    client.delete("/api/panier/lignes/7", headers=en_tetes)
    chemins = [(r.method, r.url.path) for s, r in fausse_api.requetes if s == "commandes"]
    assert chemins == [
        ("GET", "/commandes/NS-2026-000001"),
        ("POST", "/commandes/NS-2026-000001/paiement"),
        ("PUT", "/panier/lignes/7"),
        ("DELETE", "/panier/lignes/7"),
    ]


def test_la_reference_est_transmise_encodee(
    client: TestClient, jeton_client: str, fausse_api: FausseApi
) -> None:
    client.get("/api/commandes/a%20b%3Fc", headers=entete(jeton_client))
    assert fausse_api.derniere("commandes").url.raw_path == b"/commandes/a%20b%3Fc"


def test_une_suppression_renvoie_204_sans_corps(
    client: TestClient, jeton_gestionnaire: str
) -> None:
    reponse = client.delete("/api/admin/produits/1", headers=entete(jeton_gestionnaire))
    assert reponse.status_code == 204
    assert reponse.content == b""


def test_les_routes_de_stock_ne_sont_pas_exposees(
    client: TestClient, jeton_gestionnaire: str
) -> None:
    for chemin in (
        "/api/catalogue/produits/1/disponibilite",
        "/api/admin/produits/1/decrement-stock",
    ):
        reponse = client.post(chemin, headers=entete(jeton_gestionnaire))
        assert reponse.status_code in (404, 405)


def test_un_identifiant_non_numerique_donne_une_erreur_interne(
    client: TestClient, jeton_client: str
) -> None:
    reponse = client.put("/api/panier/lignes/abc", content=b"{}", headers=entete(jeton_client))
    assert reponse.status_code == 500
    assert reponse.json() == {
        "code": "ERREUR_INTERNE",
        "message": "Erreur interne de la passerelle.",
        "details": [],
    }
    reponse = client.get("/api/catalogue/produits/1_0")
    assert reponse.status_code == 500


def test_un_service_aval_arrete_donne_503(
    client: TestClient, fausse_api: FausseApi, jeton_client: str
) -> None:
    fausse_api.panne = True
    attendu = {
        "code": "SERVICE_INDISPONIBLE",
        "message": "Un service downstream est injoignable.",
        "details": [],
    }
    reponse = client.get("/api/catalogue/produits")
    assert reponse.status_code == 503
    assert reponse.json() == attendu
    assert client.get("/api/panier", headers=entete(jeton_client)).json() == attendu


def test_la_reponse_de_commande_est_relayee_telle_quelle(
    client: TestClient, jeton_client: str
) -> None:
    reponse = client.get("/api/commandes", headers=entete(jeton_client))
    assert reponse.content == b"[" + COMMANDE + b"]"
