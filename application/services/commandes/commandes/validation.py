"""Lecture du corps des requetes et controle des champs, avec les messages attendus."""

import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from semishop_commun.erreurs import Detail, ErreurMetier, requete_invalide
from semishop_commun.json_io import lire_json

ENTIER_MAX = 2**31 - 1
ENTIER_MIN = -(2**31)
LONG_MAX = 2**63 - 1
LONG_MIN = -(2**63)

MOTIF_ENTIER = re.compile(r"[+-]?[0-9]+")
CARACTERES_DE_ROGNAGE = "".join(chr(code) for code in range(33))


def rogner(texte: str) -> str:
    """Retire les espaces et caracteres de controle au debut et a la fin."""
    return texte.strip(CARACTERES_DE_ROGNAGE)


def est_blanc(texte: str | None) -> bool:
    return texte is None or texte.strip() == ""


def requete_mal_formee() -> ErreurMetier:
    return requete_invalide("REQUETE_INVALIDE", "Requete mal formee.")


def champs_invalides(details: list[Detail]) -> ErreurMetier:
    return requete_invalide("VALIDATION", "Requete invalide.", details)


def lire_identifiant(texte: str) -> int:
    """Convertit un identifiant de chemin ou d'en-tete en entier (64 bits)."""
    brut = rogner(texte)
    if MOTIF_ENTIER.fullmatch(brut) is None:
        raise requete_mal_formee()
    valeur = int(brut)
    if not LONG_MIN <= valeur <= LONG_MAX:
        raise requete_mal_formee()
    return valeur


def lire_en_tete_client(texte: str | None) -> int | None:
    """Valeur de l'en-tete X-Client-Id ; None si l'en-tete est absent ou vide."""
    if texte is None or rogner(texte) == "":
        return None
    return lire_identifiant(texte)


def lire_corps(octets: bytes) -> dict[str, Any]:
    """Decode le corps JSON, qui doit etre un objet."""
    if octets.strip() == b"":
        raise requete_mal_formee()
    try:
        contenu = lire_json(octets)
    except ValueError:
        raise requete_mal_formee() from None
    if not isinstance(contenu, dict):
        raise requete_mal_formee()
    return contenu


def en_nombre_entier(valeur: Any, minimum: int, maximum: int) -> int | None:
    """Valeur JSON lue comme un entier : nombre, nombre a virgule tronque, ou texte numerique."""
    if valeur is None:
        return None
    if isinstance(valeur, bool):
        raise requete_mal_formee()
    if isinstance(valeur, str):
        brut = rogner(valeur)
        if brut == "":
            return None
        if MOTIF_ENTIER.fullmatch(brut) is None:
            raise requete_mal_formee()
        nombre = int(brut)
    elif isinstance(valeur, int):
        nombre = valeur
    elif isinstance(valeur, Decimal):
        nombre = int(valeur)
    else:
        raise requete_mal_formee()
    if not minimum <= nombre <= maximum:
        raise requete_mal_formee()
    return nombre


def en_texte(valeur: Any) -> str | None:
    """Valeur JSON lue comme un texte ; les nombres et booleens sont convertis."""
    if valeur is None or isinstance(valeur, str):
        return valeur
    if isinstance(valeur, bool):
        return "true" if valeur else "false"
    if isinstance(valeur, int | Decimal):
        return str(valeur)
    raise requete_mal_formee()


@dataclass(frozen=True)
class DemandeAjoutLigne:
    produit_id: int
    quantite: int


@dataclass(frozen=True)
class DemandeQuantite:
    quantite: int


def controler_quantite(quantite: int | None, details: list[Detail]) -> None:
    if quantite is None:
        details.append(Detail("quantite", "quantite est obligatoire"))
    elif quantite < 1:
        details.append(Detail("quantite", "quantite doit etre >= 1"))


def valider_ajout_ligne(corps: dict[str, Any]) -> DemandeAjoutLigne:
    """Controle le corps de POST /panier/lignes."""
    produit_id = en_nombre_entier(corps.get("produitId"), LONG_MIN, LONG_MAX)
    quantite = en_nombre_entier(corps.get("quantite"), ENTIER_MIN, ENTIER_MAX)
    details: list[Detail] = []
    if produit_id is None:
        details.append(Detail("produitId", "produitId est obligatoire"))
    controler_quantite(quantite, details)
    if details or produit_id is None or quantite is None:
        raise champs_invalides(details)
    return DemandeAjoutLigne(produit_id, quantite)


def valider_quantite(corps: dict[str, Any]) -> DemandeQuantite:
    """Controle le corps de PUT /panier/lignes/{id}."""
    quantite = en_nombre_entier(corps.get("quantite"), ENTIER_MIN, ENTIER_MAX)
    details: list[Detail] = []
    controler_quantite(quantite, details)
    if details or quantite is None:
        raise champs_invalides(details)
    return DemandeQuantite(quantite)


def valider_texte_obligatoire(corps: dict[str, Any], champ: str) -> str:
    """Controle un champ texte non blanc (moyen de paiement, statut)."""
    valeur = en_texte(corps.get(champ))
    if valeur is None or est_blanc(valeur):
        raise champs_invalides([Detail(champ, f"{champ} est obligatoire")])
    return valeur


def resoudre_client(entete: int | None, client_par_defaut: int | None) -> int:
    """Client de la requete : l'en-tete s'il est present, sinon le client par defaut."""
    if entete is not None:
        return entete
    if client_par_defaut is not None:
        return client_par_defaut
    raise requete_invalide("CLIENT_ID_REQUIS", "L'en-tete X-Client-Id est requis.")
