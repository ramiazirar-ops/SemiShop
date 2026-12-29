from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from semishop_commun import base
from semishop_commun.erreurs import installer_gestionnaires, introuvable


class FausseConnexion:
    def __init__(self, evenements: list[str]) -> None:
        self.evenements = evenements

    def execute(self, requete: str) -> None:
        self.evenements.append(f"execute:{requete}")


class FaussePool:
    """Reproduit le comportement de `pool.connection()` : commit ou rollback en sortie."""

    def __init__(self) -> None:
        self.evenements: list[str] = []

    @contextmanager
    def connection(self) -> Iterator[FausseConnexion]:
        self.evenements.append("ouverture")
        try:
            yield FausseConnexion(self.evenements)
        except BaseException:
            self.evenements.append("rollback")
            raise
        else:
            self.evenements.append("commit")


@pytest.fixture
def pool(monkeypatch: pytest.MonkeyPatch) -> FaussePool:
    fausse = FaussePool()
    monkeypatch.setattr(base, "_pool", fausse)
    return fausse


def test_pool_absent() -> None:
    base.fermer_pool()
    with pytest.raises(RuntimeError):
        base.pool_courant()


def test_transaction_valide_en_sortie_normale(pool: FaussePool) -> None:
    with base.transaction():
        pass
    assert pool.evenements == ["ouverture", "commit"]


def test_transaction_annulee_sur_exception(pool: FaussePool) -> None:
    with pytest.raises(ValueError), base.transaction():
        raise ValueError("echec")
    assert pool.evenements == ["ouverture", "rollback"]


def test_base_disponible(pool: FaussePool) -> None:
    assert base.base_disponible() is True
    assert pool.evenements == ["ouverture", "execute:SELECT 1", "commit"]


def creer_app() -> FastAPI:
    app = FastAPI()
    installer_gestionnaires(app, "Erreur interne.")

    @app.get("/ok")
    def ok(conn: base.Connexion) -> dict[str, bool]:
        conn.execute("SELECT 1")
        return {"ok": True}

    @app.get("/echec")
    def echec(conn: base.Connexion) -> Any:
        raise introuvable("PRODUIT_INTROUVABLE", "Produit introuvable pour l'identifiant 1.")

    return app


def test_dependance_valide_avant_l_envoi_de_la_reponse(pool: FaussePool) -> None:
    reponse = TestClient(creer_app()).get("/ok")
    assert reponse.status_code == 200
    assert pool.evenements == ["ouverture", "execute:SELECT 1", "commit"]


def test_dependance_annule_quand_la_route_leve_une_erreur(pool: FaussePool) -> None:
    reponse = TestClient(creer_app()).get("/echec")
    assert reponse.status_code == 404
    assert pool.evenements == ["ouverture", "rollback"]


def test_creation_du_pool_delai_et_controle_de_connexion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recus: dict[str, Any] = {}

    class FauxPool:
        def __init__(self, **options: Any) -> None:
            recus.update(options)
            self.ouvert = False

        def open(self) -> None:
            self.ouvert = True

    monkeypatch.setattr(base, "ConnectionPool", FauxPool)
    monkeypatch.setattr(base, "_pool", None)
    FauxPool.check_connection = staticmethod(lambda connexion: None)  # type: ignore[attr-defined]
    cree = base.creer_pool("postgresql://h:5432/db", "u", "p", 7)
    assert recus["timeout"] == 5.0
    assert recus["check"] is FauxPool.check_connection  # type: ignore[attr-defined]
    assert recus["max_size"] == 7
    assert recus["kwargs"]["user"] == "u"
    assert cree.ouvert is True
    assert base.pool_courant() is cree
    base._pool = None


def test_parametres_acceptes_par_le_pool_reel() -> None:
    from psycopg_pool import ConnectionPool

    pool = ConnectionPool(
        "postgresql://localhost/inexistante",
        open=False,
        timeout=5.0,
        check=ConnectionPool.check_connection,
    )
    assert pool.timeout == 5.0
