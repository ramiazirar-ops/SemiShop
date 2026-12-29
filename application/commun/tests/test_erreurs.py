import json
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from semishop_commun.erreurs import (
    Detail,
    ErreurMetier,
    conflit,
    installer_gestionnaires,
    introuvable,
    regle_metier,
    requete_invalide,
)


def creer_app(**options: Any) -> FastAPI:
    app = FastAPI()
    installer_gestionnaires(app, "Une erreur interne est survenue.", **options)

    @app.get("/produits/{identifiant}")
    def produit(identifiant: int) -> dict[str, int]:
        return {"id": identifiant}

    @app.get("/introuvable")
    def absent() -> None:
        raise introuvable("PRODUIT_INTROUVABLE", "Produit introuvable pour l'identifiant 9.")

    @app.get("/conflit")
    def en_conflit() -> None:
        raise conflit("SKU_EXISTANT", "Un produit avec ce sku existe deja.", [Detail("sku", "X")])

    @app.get("/invalide")
    def invalide() -> None:
        raise requete_invalide("VALIDATION", "Requete invalide.")

    @app.get("/regle")
    def regle() -> None:
        raise regle_metier("PANIER_VIDE", "Le panier est vide.")

    @app.get("/panne")
    def panne() -> None:
        raise RuntimeError("secret interne")

    return app


def appeler(chemin: str, **options: Any) -> tuple[int, dict[str, object], str]:
    client = TestClient(creer_app(**options), raise_server_exceptions=False)
    reponse = client.get(chemin)
    return reponse.status_code, reponse.json(), reponse.headers["content-type"]


def test_erreur_metier_ordre_des_cles_et_details_vide() -> None:
    client = TestClient(creer_app())
    reponse = client.get("/introuvable")
    assert reponse.status_code == 404
    assert reponse.content == (
        b'{"code":"PRODUIT_INTROUVABLE",'
        b'"message":"Produit introuvable pour l\'identifiant 9.","details":[]}'
    )
    assert reponse.headers["content-type"] == "application/json"


def test_conflit_avec_details() -> None:
    statut, corps, _ = appeler("/conflit")
    assert statut == 409
    assert corps["details"] == [{"champ": "sku", "raison": "X"}]


def test_statuts_des_fabriques() -> None:
    assert appeler("/invalide")[0] == 400
    assert appeler("/regle")[0] == 422


def test_erreur_interne_masque_la_cause() -> None:
    statut, corps, _ = appeler("/panne")
    assert statut == 500
    assert corps == {
        "code": "ERREUR_INTERNE",
        "message": "Une erreur interne est survenue.",
        "details": [],
    }


def test_validation_fastapi_devient_400() -> None:
    statut, corps, _ = appeler("/produits/abc")
    assert statut == 400
    assert corps == {
        "code": "VALIDATION",
        "message": "Parametre de type invalide.",
        "details": [
            {"champ": "identifiant", "raison": "type attendu incorrect pour la valeur fournie"}
        ],
    }


def test_validation_avec_options_du_service() -> None:
    statut, corps, _ = appeler(
        "/produits/abc",
        code_lecture="REQUETE_INVALIDE",
        message_lecture="Requete mal formee.",
        avec_details=False,
    )
    assert statut == 400
    assert corps == {"code": "REQUETE_INVALIDE", "message": "Requete mal formee.", "details": []}


def test_route_inconnue_corps_par_defaut() -> None:
    statut, corps, _ = appeler("/nulle-part")
    assert statut == 404
    assert list(corps) == ["timestamp", "status", "error", "path"]
    assert corps["status"] == 404
    assert corps["error"] == "Not Found"
    assert corps["path"] == "/nulle-part"
    assert str(corps["timestamp"]).endswith("Z")


def test_methode_non_autorisee() -> None:
    client = TestClient(creer_app())
    reponse = client.post("/introuvable")
    assert reponse.status_code == 405
    assert reponse.json()["error"] == "Method Not Allowed"
    assert "allow" in reponse.headers


def test_erreur_metier_conserve_ses_attributs() -> None:
    erreur = ErreurMetier(409, "X", "msg", (Detail("a", "b"),))
    assert (erreur.statut, erreur.code, erreur.message) == (409, "X", "msg")
    assert erreur.details == [Detail("a", "b")]
    assert json.loads(b'{"a":1}') == {"a": 1}
