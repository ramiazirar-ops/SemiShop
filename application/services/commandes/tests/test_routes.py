"""Tests des routes avec le client de test de FastAPI, sans base ni reseau."""

from collections.abc import Iterator
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from commandes.config import Parametres
from commandes.dependances import obtenir_parametres, obtenir_service
from commandes.main import creer_application
from tests.conftest import TAUX, Contexte


def parametres(client_par_defaut: int | None = 1) -> Parametres:
    return Parametres("", "", "", 1, 8082, "", 1000, client_par_defaut, TAUX, "")


@pytest.fixture
def client(contexte: Contexte) -> Iterator[TestClient]:
    app = creer_application(avec_base=False)
    app.dependency_overrides[obtenir_service] = lambda: contexte.service
    app.dependency_overrides[obtenir_parametres] = lambda: parametres()
    yield TestClient(app)


def test_ajout_au_panier_renvoie_201_et_les_cles_dans_l_ordre(client: TestClient) -> None:
    reponse = client.post(
        "/panier/lignes", json={"produitId": 1, "quantite": 2}, headers={"X-Client-Id": "1"}
    )
    assert reponse.status_code == 201
    assert reponse.headers["content-type"] == "application/json"
    corps = reponse.json()
    assert list(corps) == [
        "reference",
        "statut",
        "montantHt",
        "montantTva",
        "montantTtc",
        "dateCreation",
        "dateMaj",
        "lignes",
    ]
    assert list(corps["lignes"][0]) == [
        "id",
        "produitId",
        "libelleProduit",
        "prixUnitaireHt",
        "quantite",
        "totalLigneTtc",
    ]
    assert corps["dateMaj"] == "2026-12-04T10:15:30.120Z"


def test_les_montants_gardent_leur_echelle_dans_le_json(client: TestClient) -> None:
    reponse = client.post("/panier/lignes", json={"produitId": 1, "quantite": 2})
    assert '"montantHt":1098.00' in reponse.text
    assert '"prixUnitaireHt":549.00' in reponse.text
    assert '"totalLigneTtc":1317.60' in reponse.text
    assert reponse.json()["lignes"][0]["totalLigneTtc"] == pytest.approx(float(Decimal("1317.60")))


def test_consultation_du_panier_apres_ajout(client: TestClient) -> None:
    client.post("/panier/lignes", json={"produitId": 2, "quantite": 1})
    reponse = client.get("/panier")
    assert reponse.status_code == 200
    assert reponse.json()["lignes"][0]["libelleProduit"] == "Souris sans fil"


def test_corps_invalide(client: TestClient) -> None:
    reponse = client.post("/panier/lignes", json={"produitId": 1})
    assert reponse.status_code == 400
    assert reponse.json() == {
        "code": "VALIDATION",
        "message": "Requete invalide.",
        "details": [{"champ": "quantite", "raison": "quantite est obligatoire"}],
    }


def test_corps_illisible(client: TestClient) -> None:
    reponse = client.post("/panier/lignes", content=b"pas du json")
    assert reponse.status_code == 400
    assert reponse.json() == {
        "code": "REQUETE_INVALIDE",
        "message": "Requete mal formee.",
        "details": [],
    }


def test_en_tete_client_invalide(client: TestClient) -> None:
    reponse = client.get("/panier", headers={"X-Client-Id": "abc"})
    assert reponse.status_code == 400
    assert reponse.json()["code"] == "REQUETE_INVALIDE"


def test_client_requis_sans_defaut(contexte: Contexte) -> None:
    app = creer_application(avec_base=False)
    app.dependency_overrides[obtenir_service] = lambda: contexte.service
    app.dependency_overrides[obtenir_parametres] = lambda: parametres(None)
    reponse = TestClient(app).get("/panier")
    assert reponse.status_code == 400
    assert reponse.json()["code"] == "CLIENT_ID_REQUIS"


def test_identifiant_de_ligne_non_numerique(client: TestClient) -> None:
    reponse = client.delete("/panier/lignes/abc")
    assert reponse.status_code == 400
    assert reponse.json()["code"] == "REQUETE_INVALIDE"


def test_suppression_renvoie_204_sans_corps(client: TestClient) -> None:
    ajout = client.post("/panier/lignes", json={"produitId": 2, "quantite": 1}).json()
    reponse = client.delete(f"/panier/lignes/{ajout['lignes'][0]['id']}")
    assert reponse.status_code == 204
    assert reponse.content == b""


def test_modification_de_quantite(client: TestClient) -> None:
    ajout = client.post("/panier/lignes", json={"produitId": 2, "quantite": 1}).json()
    reponse = client.put(f"/panier/lignes/{ajout['lignes'][0]['id']}", json={"quantite": 3})
    assert reponse.status_code == 200
    assert reponse.json()["lignes"][0]["quantite"] == 3


def test_parcours_commande_et_paiement(client: TestClient) -> None:
    client.post("/panier/lignes", json={"produitId": 1, "quantite": 1})
    validee = client.post("/commandes")
    assert validee.status_code == 201
    reference = validee.json()["reference"]
    assert validee.json()["statut"] == "VALIDEE"

    liste = client.get("/commandes")
    assert [c["reference"] for c in liste.json()] == [reference]
    assert client.get(f"/commandes/{reference}").status_code == 200

    paiement = client.post(f"/commandes/{reference}/paiement", json={"moyen": "CB"})
    assert paiement.status_code == 200
    corps = paiement.json()
    assert list(corps) == ["moyen", "montantTtc", "statutPaiement", "commande"]
    assert corps["statutPaiement"] == "ACCEPTE"
    assert corps["commande"]["statut"] == "PAYEE"


def test_commande_inconnue(client: TestClient) -> None:
    reponse = client.get("/commandes/NS-2026-000404")
    assert reponse.status_code == 404
    assert reponse.json()["code"] == "COMMANDE_INTROUVABLE"


def test_administration(client: TestClient) -> None:
    client.post("/panier/lignes", json={"produitId": 1, "quantite": 1})
    reference = client.post("/commandes").json()["reference"]
    assert len(client.get("/admin/commandes").json()) == 1
    assert client.get("/admin/commandes?statut=PAYEE").json() == []
    reponse = client.put(f"/admin/commandes/{reference}/statut", json={"statut": "payee"})
    assert reponse.status_code == 200
    assert reponse.json()["statut"] == "PAYEE"
    refus = client.put(f"/admin/commandes/{reference}/statut", json={"statut": "LIVREE"})
    assert refus.status_code == 409
    assert refus.json()["code"] == "TRANSITION_INVALIDE"
    inconnu = client.get("/admin/commandes?statut=perdue")
    assert inconnu.status_code == 422
    assert inconnu.json()["code"] == "STATUT_INCONNU"


def test_route_inconnue_et_documentation(client: TestClient) -> None:
    assert client.get("/nulle-part").status_code == 404
    assert client.get("/panier/", follow_redirects=False).status_code == 404
    assert client.get("/docs/oauth2-redirect").status_code == 404
    assert client.get("/v3/api-docs").json()["info"]["title"] == "SemiShop Commandes"
    assert client.get("/swagger-ui.html").status_code == 200
    assert client.get("/actuator/health").json() == {"status": "UP"}
