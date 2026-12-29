"""Reglages de la boutique, lus dans les variables d'environnement."""

from dataclasses import dataclass

from semishop_commun.config import lire_entier, lire_env


@dataclass(frozen=True)
class Reglages:
    api_base_url: str
    secret_flash: str
    fuseau: str
    taille_page: int
    taille_selection: int
    taille_admin: int
    tva_defaut: float
    base_produits: str
    delai_connexion_ms: int
    delai_lecture_ms: int


def lire_reglages() -> Reglages:
    """Lit les variables d'environnement avec les valeurs par defaut du contrat."""
    return Reglages(
        api_base_url=lire_env("API_BASE_URL", "http://passerelle:8083/api"),
        secret_flash=lire_env("SECRET_FLASH", "dev-flash-secret-change-me"),
        fuseau=lire_env("BOUTIQUE_TIMEZONE", "Europe/Paris"),
        taille_page=lire_entier("PAGE_SIZE", 12),
        taille_selection=lire_entier("HOME_SELECTION_SIZE", 4),
        taille_admin=lire_entier("ADMIN_PAGE_SIZE", 200),
        tva_defaut=float(lire_env("TVA_DEFAUT", "0.2")),
        base_produits=lire_env("PRODUCTS_BASE", "/products"),
        delai_connexion_ms=lire_entier("SEMISHOP_HTTP_CONNECT_TIMEOUT_MS", 2000),
        delai_lecture_ms=lire_entier("SEMISHOP_HTTP_READ_TIMEOUT_MS", 10000),
    )
