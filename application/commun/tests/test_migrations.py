from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

from semishop_commun import migrations
from semishop_commun.migrations import (
    appliquer_migrations,
    lister_migrations,
    sans_instructions_de_transaction,
)


class Resultat:
    def __init__(self, lignes: list[dict[str, Any]]) -> None:
        self.lignes = lignes

    def fetchall(self) -> list[dict[str, Any]]:
        return self.lignes


class FausseConnexion:
    def __init__(self, deja: list[int], echec_sur: str | None = None) -> None:
        self.deja = deja
        self.echec_sur = echec_sur
        self.instructions: list[str] = []
        self.rollbacks = 0
        self.commits = 0

    def execute(self, requete: str, params: tuple[Any, ...] | None = None) -> Resultat:
        self.instructions.append(requete.strip().split("\n")[0] + (f" {params}" if params else ""))
        if self.echec_sur and self.echec_sur in requete:
            raise RuntimeError("echec simule")
        if requete.startswith("SELECT version"):
            return Resultat([{"version": v} for v in self.deja])
        return Resultat([])

    def commit(self) -> None:
        self.commits += 1

    def rollback(self) -> None:
        self.rollbacks += 1


class FaussePool:
    def __init__(self, connexion: FausseConnexion) -> None:
        self._connexion = connexion

    @contextmanager
    def connection(self) -> Any:
        yield self._connexion


@pytest.fixture
def dossier(tmp_path: Path) -> Path:
    (tmp_path / "V2__jeu_standard.sql").write_text("BEGIN;\nINSERT INTO t VALUES (1);\nCOMMIT;\n")
    (tmp_path / "V1__schema.sql").write_text("CREATE TABLE t (id int);\n")
    (tmp_path / "V10__suite.sql").write_text("ALTER TABLE t ADD COLUMN x int;\n")
    (tmp_path / "notes.txt").write_text("ignore")
    return tmp_path


def test_ordre_numerique(dossier: Path) -> None:
    assert [m.version for m in lister_migrations(dossier)] == [1, 2, 10]
    assert [m.nom for m in lister_migrations(dossier)] == ["schema", "jeu_standard", "suite"]


def test_version_en_double(tmp_path: Path) -> None:
    (tmp_path / "V1__a.sql").write_text("SELECT 1;")
    (tmp_path / "V01__b.sql").write_text("SELECT 1;")
    with pytest.raises(ValueError):
        lister_migrations(tmp_path)


def test_instructions_de_transaction_retirees() -> None:
    texte = sans_instructions_de_transaction("BEGIN;\nSELECT 1;\n  commit;\n")
    assert texte == "SELECT 1;\n"


def test_applique_les_migrations_manquantes(dossier: Path) -> None:
    connexion = FausseConnexion(deja=[1])
    versions = appliquer_migrations(FaussePool(connexion), dossier)
    assert versions == [2, 10]
    suivi = [i for i in connexion.instructions if i.startswith("INSERT INTO schema_migrations")]
    assert suivi == [
        "INSERT INTO schema_migrations (version, nom) VALUES (%s, %s) (2, 'jeu_standard')",
        "INSERT INTO schema_migrations (version, nom) VALUES (%s, %s) (10, 'suite')",
    ]
    assert connexion.instructions[0].startswith("SELECT pg_advisory_lock")
    assert connexion.instructions[-1].startswith("SELECT pg_advisory_unlock")
    assert not any("BEGIN" in i for i in connexion.instructions)


def test_rien_a_faire(dossier: Path) -> None:
    connexion = FausseConnexion(deja=[1, 2, 10])
    assert appliquer_migrations(FaussePool(connexion), str(dossier)) == []


def test_echec_annule_et_libere_le_verrou(dossier: Path) -> None:
    connexion = FausseConnexion(deja=[], echec_sur="CREATE TABLE t")
    with pytest.raises(RuntimeError):
        appliquer_migrations(FaussePool(connexion), dossier)
    assert connexion.rollbacks == 1
    assert connexion.instructions[-1].startswith("SELECT pg_advisory_unlock")


def test_cle_de_verrou_constante() -> None:
    assert isinstance(migrations.CLE_VERROU, int)


class ConnexionVerrouEnPanne(FausseConnexion):
    """Echoue a la liberation du verrou (connexion perdue apres l'erreur d'origine)."""

    def execute(self, requete: str, params: tuple[Any, ...] | None = None) -> Resultat:
        if "pg_advisory_unlock" in requete:
            raise ConnectionError("connexion perdue")
        return super().execute(requete, params)


def test_echec_de_liberation_ne_masque_pas_l_erreur_d_origine(dossier: Path) -> None:
    connexion = ConnexionVerrouEnPanne(deja=[], echec_sur="CREATE TABLE t")
    with pytest.raises(RuntimeError, match="echec simule"):
        appliquer_migrations(FaussePool(connexion), dossier)
    assert connexion.rollbacks == 1


def test_echec_de_liberation_sans_erreur_prealable_est_signale(dossier: Path) -> None:
    connexion = ConnexionVerrouEnPanne(deja=[1, 2, 10])
    with pytest.raises(ConnectionError):
        appliquer_migrations(FaussePool(connexion), dossier)
