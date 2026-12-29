from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.doubles import DepotCategoriesMemoire, DepotProduitsMemoire


def corps_valide(**champs: object) -> dict[str, object]:
    base: dict[str, object] = {
        "sku": "NEW-1",
        "libelle": "Nouveau",
        "categorieId": 1,
        "grade": "B",
        "prixHt": 12.5,
    }
    base.update(champs)
    return base


def test_liste_ordre_des_cles_et_echelle(client: TestClient) -> None:
    reponse = client.get("/produits")
    assert reponse.status_code == 200
    assert reponse.headers["content-type"] == "application/json"
    texte = reponse.text
    assert texte.startswith('{"contenu":[{"id":1,"sku":"TST-0001","libelle":"Portable alpha",')
    assert '"prixHt":549.00,"tauxTva":0.200,"stock":5,"actif":true,"garantieMois":12' in texte
    assert texte.endswith('],"page":0,"taille":20,"total":3}')


def test_liste_filtres(client: TestClient) -> None:
    assert client.get("/produits?categorie=ecrans").json()["total"] == 1
    assert client.get("/produits?grade=b").json()["total"] == 1
    assert client.get("/produits?q=GAMMA").json()["total"] == 1
    assert client.get("/produits?taille=1&page=2").json()["contenu"][0]["id"] == 3


def test_liste_erreurs(client: TestClient) -> None:
    r = client.get("/produits?grade=Z")
    assert r.status_code == 400
    assert r.json() == {
        "code": "VALIDATION",
        "message": "Le grade doit valoir A, B ou C.",
        "details": [{"champ": "grade", "raison": "valeur=Z"}],
    }
    r = client.get("/produits?page=x")
    assert r.status_code == 400
    assert r.json()["details"] == [
        {"champ": "page", "raison": "type attendu incorrect pour la valeur fournie"}
    ]


def test_detail_et_disponibilite(client: TestClient) -> None:
    assert client.get("/produits/1").json()["sku"] == "TST-0001"
    assert client.get("/produits/1/disponibilite").text == (
        '{"id":1,"libelle":"Portable alpha","stock":5,"prixHt":549.00,"tauxTva":0.200,"actif":true}'
    )
    r = client.get("/produits/99")
    assert r.status_code == 404
    assert r.json()["code"] == "PRODUIT_INTROUVABLE"
    assert client.get("/produits/99/disponibilite").status_code == 404
    r = client.get("/produits/abc")
    assert r.status_code == 400
    assert r.json()["details"][0]["champ"] == "id"


def test_creation_renvoie_les_valeurs_de_la_requete(client: TestClient) -> None:
    r = client.post("/produits", json=corps_valide())
    assert r.status_code == 201
    assert r.text == (
        '{"id":4,"sku":"NEW-1","libelle":"Nouveau","description":null,"categorieId":1,'
        '"grade":"B","prixHt":12.5,"tauxTva":0.200,"stock":0,"actif":true,'
        '"garantieMois":12,"imageHash":null}'
    )


def test_creation_erreurs(client: TestClient) -> None:
    r = client.post("/produits", json={})
    assert r.status_code == 400
    assert len(r.json()["details"]) == 5
    r = client.post("/produits", content=b"pas du json")
    assert r.json()["code"] == "CORPS_ILLISIBLE"
    r = client.post("/produits", json=corps_valide(sku="TST-0001"))
    assert (r.status_code, r.json()["code"]) == (409, "SKU_EXISTANT")
    r = client.post("/produits", json=corps_valide(categorieId=77))
    assert (r.status_code, r.json()["code"]) == (400, "CATEGORIE_INTROUVABLE")


def test_modification_et_suppression(client: TestClient, produits: DepotProduitsMemoire) -> None:
    r = client.put("/produits/1", json=corps_valide(sku="TST-0001", stock=9))
    assert r.status_code == 200
    assert r.json()["stock"] == 9 and r.json()["imageHash"] is None
    assert client.put("/produits/99", json=corps_valide()).status_code == 404
    assert client.delete("/produits/2").status_code == 204
    assert client.delete("/produits/2").status_code == 404
    assert produits.trouver(2) is None


def test_decrement_stock(client: TestClient) -> None:
    r = client.post("/produits/1/decrement-stock", json={"quantite": 2})
    assert r.status_code == 200 and r.json()["stock"] == 3
    r = client.post("/produits/1/decrement-stock", json={"quantite": 10})
    assert (r.status_code, r.json()["code"]) == (409, "STOCK_INSUFFISANT")
    r = client.post("/produits/1/decrement-stock", json={"quantite": 0})
    assert (r.status_code, r.json()["message"]) == (400, "La quantite ne peut pas etre nulle.")
    r = client.post("/produits/1/decrement-stock", json={})
    assert r.json()["details"] == [{"champ": "quantite", "raison": "La quantite est obligatoire."}]
    assert client.post("/produits/1/decrement-stock", content=b"").status_code == 400


def test_categories(client: TestClient, categories: DepotCategoriesMemoire) -> None:
    assert client.get("/categories").text == (
        '[{"id":1,"libelle":"Portables","slug":"portables","parentId":null},'
        '{"id":2,"libelle":"Ecrans","slug":"ecrans","parentId":null}]'
    )
    r = client.post("/categories", json={"libelle": "Audio", "slug": "audio", "parentId": 1})
    assert r.status_code == 201
    assert r.json() == {"id": 3, "libelle": "Audio", "slug": "audio", "parentId": 1}
    r = client.post("/categories", json={"libelle": "X", "slug": "audio"})
    assert (r.status_code, r.json()["code"]) == (409, "SLUG_EXISTANT")
    assert client.post("/categories", json={"libelle": "X", "slug": "Audio"}).status_code == 201
    r = client.post("/categories", json={"libelle": "X", "slug": "y", "parentId": 99})
    assert (r.status_code, r.json()["code"]) == (400, "PARENT_INTROUVABLE")
    assert client.post("/categories", json={}).json()["message"] == (
        "Une ou plusieurs valeurs sont invalides."
    )


def test_routes_inconnues(client: TestClient) -> None:
    r = client.get("/inconnue")
    assert r.status_code == 404 and r.json()["error"] == "Not Found"
    r = client.delete("/categories")
    assert r.status_code == 405 and r.json()["error"] == "Method Not Allowed"
    assert client.get("/produits/").status_code == 404
    assert client.get("/docs/oauth2-redirect").status_code == 404


def test_exploitation(client: TestClient) -> None:
    assert client.get("/actuator/health").json() == {"status": "UP"}
    assert "http_server_requests_seconds" in client.get("/actuator/prometheus").text
    assert client.get("/v3/api-docs").json()["info"]["title"] == "SemiShop Catalogue"
    assert client.get("/swagger-ui.html").status_code == 200


class ServiceEnPanne:
    """Depot dont l'ecriture est refusee par la base."""

    def __init__(self, erreur: Exception) -> None:
        self.erreur = erreur

    def creer(self, donnees: object) -> object:
        raise self.erreur


def test_contrainte_sql_non_prevue(app: FastAPI, client: TestClient) -> None:
    import psycopg.errors

    from catalogue import routes_produits

    for erreur in (
        psycopg.errors.NumericValueOutOfRange("numeric field overflow"),
        psycopg.errors.CheckViolation("contrainte"),
    ):
        app.dependency_overrides[routes_produits.fournir_service] = lambda e=erreur: ServiceEnPanne(
            e
        )
        r = client.post("/produits", json=corps_valide())
        assert r.status_code == 409
        assert r.text == (
            '{"code":"CONFLIT_INTEGRITE","message":"L\'operation viole une contrainte '
            'd\'integrite des donnees.","details":[]}'
        )


def test_erreur_inattendue(app: FastAPI, client: TestClient) -> None:
    from catalogue import routes_produits

    app.dependency_overrides[routes_produits.fournir_service] = lambda: ServiceEnPanne(
        RuntimeError("panne")
    )
    r = client.post("/produits", json=corps_valide())
    assert r.status_code == 500
    assert r.json() == {
        "code": "ERREUR_INTERNE",
        "message": "Une erreur interne est survenue.",
        "details": [],
    }
