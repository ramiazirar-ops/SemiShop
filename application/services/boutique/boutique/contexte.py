"""Contexte d'une requete : visiteur, panier de l'en-tete, message ephemere, reponses."""

from typing import Any
from urllib.parse import quote

from fastapi import Request
from starlette.responses import RedirectResponse, Response
from starlette.templating import Jinja2Templates

from boutique import session
from boutique.api_client import ClientApi, ErreurApi
from boutique.config import Reglages


class Contexte:
    """Tout ce qu'une vue doit savoir de la requete en cours."""

    def __init__(self, request: Request) -> None:
        self.request = request
        self.reglages: Reglages = request.app.state.reglages
        self.modeles: Jinja2Templates = request.app.state.modeles
        self.api = ClientApi(request.app.state.http, self._jeton(), self._adresse_ip())
        self.utilisateur: dict[str, Any] | None = None
        self.panier: dict[str, Any] | None = None
        self.nb_articles = 0
        self.message = session.lire_message(
            request.cookies.get(session.COOKIE_MESSAGE), self.reglages.secret_flash
        )
        self.message_affiche = False
        self.efface_session = False

    def _jeton(self) -> str | None:
        return self.request.cookies.get(session.COOKIE_JETON) or None

    def _adresse_ip(self) -> str | None:
        recue = self.request.headers.get("x-forwarded-for")
        if recue:
            return recue
        return self.request.client.host if self.request.client else None

    @property
    def connecte(self) -> bool:
        return self.utilisateur is not None

    @property
    def role(self) -> str | None:
        return self.utilisateur.get("role") if self.utilisateur else None

    @property
    def est_gestionnaire(self) -> bool:
        return self.role == "GESTIONNAIRE"

    @property
    def nom_affiche(self) -> str:
        """Nom complet de l'utilisateur, a defaut son adresse, a defaut `Gestionnaire`."""
        utilisateur = self.utilisateur or {}
        complet = " ".join(p for p in (utilisateur.get("prenom"), utilisateur.get("nom")) if p)
        return complet or utilisateur.get("email") or "Gestionnaire"

    def charger_session(self) -> None:
        """Interroge l'API sur l'utilisateur ; sans reponse valide, la session est effacee."""
        if self.api.jeton is None:
            return
        try:
            self.utilisateur = self.api.get("/auth/me")
        except ErreurApi:
            self.efface_session = True

    def charger_panier(self) -> None:
        """Panier de l'en-tete ; absent si l'API repond par une erreur."""
        if not self.connecte:
            return
        try:
            self.panier = self.api.get("/panier")
        except ErreurApi:
            return
        lignes = (self.panier or {}).get("lignes") or []
        self.nb_articles = int(sum(ligne.get("quantite") or 0 for ligne in lignes))

    def lignes_panier(self) -> list[dict[str, Any]]:
        return list((self.panier or {}).get("lignes") or [])

    def page(self, gabarit: str, **donnees: Any) -> Response:
        """Rend un gabarit (statut 200) et applique les cookies a poser ou a effacer."""
        donnees["contexte"] = self
        donnees["message"] = self.message
        reponse = self.modeles.TemplateResponse(self.request, gabarit, donnees)
        self.message_affiche = True
        return self._finaliser(reponse)

    def rediriger(
        self, adresse: str, erreur: str | None = None, succes: str | None = None
    ) -> Response:
        """Redirection 303, avec un message ephemere pour la page suivante."""
        reponse = RedirectResponse(adresse, status_code=303)
        if erreur is not None:
            session.poser_message(reponse, self.reglages.secret_flash, "erreur", erreur)
        elif succes is not None:
            session.poser_message(reponse, self.reglages.secret_flash, "succes", succes)
        return self._finaliser(reponse)

    def vers_connexion(self, retour: str) -> Response:
        """Redirection vers la page de connexion, avec retour a la page demandee."""
        return self.rediriger("/connexion?retour=" + quote(retour, safe=""))

    def _finaliser(self, reponse: Response) -> Response:
        if self.efface_session or self.api.session_invalide:
            session.effacer_session(reponse)
        if self.message_affiche and self.message is not None:
            session.effacer_message(reponse)
        return reponse


def contexte_nu(request: Request) -> Contexte:
    """Contexte sans appel a l'API."""
    return Contexte(request)


def contexte_public(request: Request) -> Contexte:
    """Contexte des pages publiques : utilisateur et panier de l'en-tete."""
    contexte = Contexte(request)
    contexte.charger_session()
    contexte.charger_panier()
    return contexte


def contexte_session(request: Request) -> Contexte:
    """Contexte avec l'utilisateur seulement (back-office)."""
    contexte = Contexte(request)
    contexte.charger_session()
    return contexte
