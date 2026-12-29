"""Cookies de session et message ephemere."""

from typing import Any

from itsdangerous import BadSignature, URLSafeSerializer
from starlette.responses import Response

COOKIE_JETON = "semishop_token"
COOKIE_ROLE = "semishop_role"
COOKIE_MESSAGE = "semishop_flash"


def poser_session(reponse: Response, jeton: str, role: str) -> None:
    """Pose les cookies de connexion (valables pour la session du navigateur)."""
    for nom, valeur in ((COOKIE_JETON, jeton), (COOKIE_ROLE, role)):
        reponse.set_cookie(nom, valeur, path="/", samesite="lax", httponly=False)


def effacer_session(reponse: Response) -> None:
    """Supprime les cookies de connexion."""
    for nom in (COOKIE_JETON, COOKIE_ROLE):
        reponse.delete_cookie(nom, path="/")


def _serialiseur(secret: str) -> URLSafeSerializer:
    return URLSafeSerializer(secret, salt="message")


def poser_message(reponse: Response, secret: str, type_message: str, texte: str) -> None:
    """Enregistre un message a afficher sur la prochaine page."""
    contenu = _serialiseur(secret).dumps({"type": type_message, "texte": texte})
    reponse.set_cookie(COOKIE_MESSAGE, contenu, path="/", samesite="lax", httponly=True)


def lire_message(valeur: str | None, secret: str) -> dict[str, Any] | None:
    """Message ephemere contenu dans le cookie, ou None s'il est absent ou alteré."""
    if not valeur:
        return None
    try:
        message = _serialiseur(secret).loads(valeur)
    except BadSignature:
        return None
    return message if isinstance(message, dict) else None


def effacer_message(reponse: Response) -> None:
    reponse.delete_cookie(COOKIE_MESSAGE, path="/")


def chemin_local(valeur: str | None) -> str | None:
    """Renvoie le chemin s'il reste sur le site (commence par / et pas par //)."""
    if not valeur or not valeur.startswith("/") or valeur.startswith("//"):
        return None
    if "\\" in valeur or "\n" in valeur or "\r" in valeur:
        return None
    return valeur
