import pytest

from semishop_commun import config


def test_lire_env_defaut_et_valeur_vide(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("X_TEST", raising=False)
    assert config.lire_env("X_TEST", "abc") == "abc"
    monkeypatch.setenv("X_TEST", "")
    assert config.lire_env("X_TEST", "abc") == ""
    monkeypatch.setenv("X_TEST", "valeur")
    assert config.lire_env("X_TEST", "abc") == "valeur"


def test_lire_entier(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("X_ENTIER", raising=False)
    assert config.lire_entier("X_ENTIER", 7) == 7
    monkeypatch.setenv("X_ENTIER", "42")
    assert config.lire_entier("X_ENTIER", 7) == 42
    monkeypatch.setenv("X_ENTIER", "")
    assert config.lire_entier("X_ENTIER", 7) == 7
    monkeypatch.setenv("X_ENTIER", "abc")
    with pytest.raises(ValueError):
        config.lire_entier("X_ENTIER", 7)


@pytest.mark.parametrize(
    ("texte", "attendu"),
    [("true", True), ("1", True), ("Oui", True), ("false", False), ("0", False), ("NON", False)],
)
def test_lire_booleen(monkeypatch: pytest.MonkeyPatch, texte: str, attendu: bool) -> None:
    monkeypatch.setenv("X_BOOL", texte)
    assert config.lire_booleen("X_BOOL", not attendu) is attendu


def test_lire_booleen_defaut_et_erreur(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("X_BOOL", raising=False)
    assert config.lire_booleen("X_BOOL", True) is True
    monkeypatch.setenv("X_BOOL", "peut-etre")
    with pytest.raises(ValueError):
        config.lire_booleen("X_BOOL", True)


@pytest.mark.parametrize(
    ("profil", "attendu"),
    [("dev", True), ("docker", True), ("DEV", True), ("prod", False), ("", False)],
)
def test_profil_dev(monkeypatch: pytest.MonkeyPatch, profil: str, attendu: bool) -> None:
    monkeypatch.setenv("SEMISHOP_PROFILE", profil)
    assert config.profil_dev() is attendu


def test_profil_dev_par_defaut(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SEMISHOP_PROFILE", raising=False)
    assert config.profil_dev() is True


def test_version_depuis_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_VERSION", "9.9.9")
    assert config.lire_version() == "9.9.9"


def test_version_depuis_fichier_du_depot(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APP_VERSION", raising=False)
    assert config.lire_version() != ""


def test_nom_service(monkeypatch: pytest.MonkeyPatch) -> None:
    config.definir_service("catalogue")
    monkeypatch.delenv("SERVICE_NAME", raising=False)
    assert config.service_courant() == "catalogue"
    assert config.nom_service_journaux() == "catalogue"
    monkeypatch.setenv("SERVICE_NAME", "autre")
    assert config.nom_service_journaux() == "autre"
