"""Configuration de la passerelle, lue dans les variables d'environnement."""

from dataclasses import dataclass
from pathlib import Path

from semishop_commun.config import lire_booleen, lire_entier, lire_env

SECRET_PAR_DEFAUT = "dev-secret-semishop-change-me"
DOSSIER_PAQUET = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Configuration:
    """Toutes les valeurs de configuration de la passerelle."""

    catalogue_url: str
    commandes_url: str
    boutique_url: str
    secret_jwt: str
    validite_jwt_secondes: int
    origines_cors: list[str]
    cors_avec_identifiants: bool
    delai_connexion_ms: int
    delai_lecture_ms: int
    debit_moyen: int
    debit_rafale: int
    fichier_utilisateurs: Path
    fichier_utilisateurs_charge: Path


def _liste(valeur: str) -> list[str]:
    return [element.strip() for element in valeur.split(",") if element.strip()]


def lire_configuration() -> Configuration:
    """Construit la configuration avec les valeurs par defaut du contrat."""
    return Configuration(
        catalogue_url=lire_env("CATALOGUE_BASE_URL", "http://catalogue:8081"),
        commandes_url=lire_env("COMMANDES_BASE_URL", "http://commandes:8082"),
        boutique_url=lire_env("BOUTIQUE_BASE_URL", "http://boutique:8084"),
        secret_jwt=lire_env("JWT_SECRET", SECRET_PAR_DEFAUT),
        validite_jwt_secondes=lire_entier("SEMISHOP_JWT_VALIDITY_SECONDS", 3600),
        origines_cors=_liste(
            lire_env(
                "SEMISHOP_CORS_ALLOWED_ORIGINS",
                "http://semishop.localhost,http://localhost,"
                "http://localhost:5173,http://localhost:3000",
            )
        ),
        cors_avec_identifiants=lire_booleen("SEMISHOP_CORS_ALLOW_CREDENTIALS", True),
        delai_connexion_ms=lire_entier("SEMISHOP_HTTP_CONNECT_TIMEOUT_MS", 2000),
        delai_lecture_ms=lire_entier("SEMISHOP_HTTP_READ_TIMEOUT_MS", 10000),
        debit_moyen=lire_entier("RATE_LIMIT_AVERAGE", 100),
        debit_rafale=lire_entier("RATE_LIMIT_BURST", 50),
        fichier_utilisateurs=Path(
            lire_env("UTILISATEURS_FILE", str(DOSSIER_PAQUET / "utilisateurs.json"))
        ),
        fichier_utilisateurs_charge=Path(
            lire_env("UTILISATEURS_CHARGE_FILE", "/data/utilisateurs-charge.json")
        ),
    )
