"""Outils communs aux vues : lecture des listes de l'API et adresses de retour."""

import math
from typing import Any

from fastapi import Request

from boutique.api_client import ClientApi, ErreurApi


def chemin_courant(request: Request) -> str:
    """Chemin de la requete, suivi de sa requete (`?...`) s'il y en a une."""
    requete = request.url.query
    return request.url.path + ("?" + requete if requete else "")


def entier(texte: str | None, defaut: int = 0) -> int:
    """Entier lu dans un texte, `defaut` si le texte n'en est pas un."""
    try:
        return int(texte or "")
    except ValueError:
        return defaut


def entier_ou_texte(texte: str) -> int | str:
    """Entier si le texte en est un, sinon le texte tel quel (l'API tranchera)."""
    try:
        return int(texte)
    except ValueError:
        return texte


def lignes_de_page(donnees: Any) -> list[dict[str, Any]]:
    """Elements d'une reponse paginee de l'API (ou d'une simple liste)."""
    if isinstance(donnees, list):
        return donnees
    if isinstance(donnees, dict):
        return list(donnees.get("contenu") or [])
    return []


def nombre_de_pages(donnees: Any, taille_demandee: int) -> int:
    """Nombre total de pages d'une reponse paginee (au moins 1)."""
    if not isinstance(donnees, dict):
        return 1
    taille = donnees.get("taille") or taille_demandee
    total = donnees.get("total")
    if total is None:
        total = len(lignes_de_page(donnees))
    return max(1, math.ceil(total / (taille or 1)))


def charger_categories(api: ClientApi) -> list[dict[str, Any]]:
    """Categories du catalogue ; liste vide si l'API repond par une erreur."""
    try:
        donnees = api.get("/catalogue/categories")
    except ErreurApi:
        return []
    return donnees if isinstance(donnees, list) else lignes_de_page(donnees)
