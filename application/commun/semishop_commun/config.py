"""Lecture de la configuration dans les variables d'environnement."""

import os
from pathlib import Path

_VRAI = {"true", "1", "yes", "oui", "on"}
_FAUX = {"false", "0", "no", "non", "off"}

_service_courant: str | None = None


def lire_env(nom: str, defaut: str) -> str:
    """Valeur de la variable, ou `defaut` si elle n'existe pas (une chaine vide est une valeur)."""
    valeur = os.environ.get(nom)
    return defaut if valeur is None else valeur


def lire_entier(nom: str, defaut: int) -> int:
    """Valeur entiere de la variable ; `defaut` si elle est absente ou vide."""
    valeur = os.environ.get(nom, "").strip()
    if valeur == "":
        return defaut
    try:
        return int(valeur)
    except ValueError:
        raise ValueError(f"La variable {nom} doit etre un entier : {valeur!r}") from None


def lire_booleen(nom: str, defaut: bool) -> bool:
    """Valeur booleenne de la variable ; `defaut` si elle est absente ou vide."""
    valeur = os.environ.get(nom, "").strip().lower()
    if valeur == "":
        return defaut
    if valeur in _VRAI:
        return True
    if valeur in _FAUX:
        return False
    raise ValueError(f"La variable {nom} doit etre un booleen : {valeur!r}")


def profil_dev() -> bool:
    """Vrai si le profil actif est `dev` ou `docker` (comptes de developpement actifs)."""
    return lire_env("SEMISHOP_PROFILE", "dev").strip().lower() in ("dev", "docker")


def definir_service(nom: str) -> None:
    """Memorise le nom logique du service (appele par les installateurs du socle)."""
    global _service_courant
    _service_courant = nom


def service_courant() -> str:
    """Nom logique du service, tel que passe aux installateurs."""
    return _service_courant or "inconnu"


def nom_service_journaux() -> str:
    """Valeur du champ `service.name` : variable SERVICE_NAME, sinon nom du service."""
    return lire_env("SERVICE_NAME", "") or service_courant()


def lire_version() -> str:
    """Contenu du fichier VERSION (variable APP_VERSION, /app/VERSION, puis dossier du depot)."""
    depuis_env = lire_env("APP_VERSION", "").strip()
    if depuis_env:
        return depuis_env
    candidats = [Path("/app/VERSION"), Path("VERSION")]
    candidats += [parent / "VERSION" for parent in Path(__file__).resolve().parents[:4]]
    for chemin in candidats:
        if chemin.is_file():
            return chemin.read_text(encoding="utf-8").strip()
    return "inconnue"
