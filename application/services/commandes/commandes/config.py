"""Parametres du service, lus dans les variables d'environnement."""

import os
from dataclasses import dataclass
from decimal import Decimal

from semishop_commun.config import lire_entier, lire_env


@dataclass(frozen=True)
class Parametres:
    """Valeurs de configuration du service commandes."""

    db_url: str
    db_user: str
    db_password: str
    db_pool_max: int
    port: int
    catalogue_base_url: str
    catalogue_delai_ms: int
    client_par_defaut: int | None
    taux_tva: Decimal
    dossier_migrations: str


def lire_client_par_defaut() -> int | None:
    """Client utilise quand l'en-tete X-Client-Id est absent ; None si la variable est vide."""
    valeur = os.environ.get("SEMISHOP_DEFAULT_CLIENT_ID", "1").strip()
    if valeur == "":
        return None
    return int(valeur)


def lire_parametres() -> Parametres:
    """Lit tous les parametres du service."""
    return Parametres(
        db_url=lire_env("DB_URL", "postgresql://postgres:5432/metier_db"),
        db_user=lire_env("DB_USER", "semishop"),
        db_password=lire_env("DB_PASSWORD", "semishop"),
        db_pool_max=lire_entier("DB_POOL_MAX", 10),
        port=lire_entier("SERVER_PORT", 8082),
        catalogue_base_url=lire_env("CATALOGUE_BASE_URL", "http://catalogue:8081"),
        catalogue_delai_ms=lire_entier("CATALOGUE_TIMEOUT_MS", 3000),
        client_par_defaut=lire_client_par_defaut(),
        taux_tva=Decimal(lire_env("SEMISHOP_COMMANDE_TAUX_TVA", "0.200")),
        dossier_migrations=lire_env("MIGRATIONS_DIR", "/app/migrations/metier_db"),
    )
