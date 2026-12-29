"""Configuration du service catalogue, lue dans les variables d'environnement."""

from dataclasses import dataclass
from decimal import Decimal
from functools import lru_cache

from semishop_commun.config import lire_entier, lire_env


@dataclass(frozen=True)
class Parametres:
    """Valeurs par defaut et bornes metier du catalogue."""

    taux_tva_defaut: Decimal
    garantie_defaut_mois: int
    page_taille_defaut: int
    page_taille_max: int


@dataclass(frozen=True)
class AccesBase:
    """Parametres de connexion a `referentiel_db`."""

    url: str
    utilisateur: str
    mot_de_passe: str
    connexions_max: int
    dossier_migrations: str


def lire_parametres() -> Parametres:
    return Parametres(
        taux_tva_defaut=Decimal(lire_env("SEMISHOP_CATALOGUE_TVA_DEFAUT", "0.200")),
        garantie_defaut_mois=lire_entier("SEMISHOP_CATALOGUE_GARANTIE_DEFAUT_MOIS", 12),
        page_taille_defaut=lire_entier("SEMISHOP_CATALOGUE_PAGE_TAILLE_DEFAUT", 20),
        page_taille_max=lire_entier("SEMISHOP_CATALOGUE_PAGE_TAILLE_MAX", 100),
    )


def lire_acces_base() -> AccesBase:
    return AccesBase(
        url=lire_env("DB_URL", "postgresql://postgres:5432/referentiel_db"),
        utilisateur=lire_env("DB_USER", "semishop"),
        mot_de_passe=lire_env("DB_PASSWORD", "semishop"),
        connexions_max=lire_entier("DB_POOL_MAX", 10),
        dossier_migrations=lire_env("MIGRATIONS_DIR", "/app/migrations/referentiel_db"),
    )


@lru_cache(maxsize=1)
def parametres() -> Parametres:
    """Parametres metier, lus une seule fois."""
    return lire_parametres()
