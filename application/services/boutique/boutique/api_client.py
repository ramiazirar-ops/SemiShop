"""Appels de la boutique vers la passerelle."""

import json
from typing import Any

import httpx

MESSAGE_RESEAU = "Service indisponible. Verifiez que la stack est demarree."


class ErreurApi(Exception):
    """Reponse d'erreur de l'API (statut 0 : passerelle injoignable)."""

    def __init__(self, statut: int, code: str, message: str) -> None:
        super().__init__(message)
        self.statut = statut
        self.code = code
        self.message = message


class ClientApi:
    """Client de l'API pour une requete de navigateur : jeton et adresse du visiteur."""

    def __init__(self, http: httpx.Client, jeton: str | None, adresse_ip: str | None) -> None:
        self.http = http
        self.jeton = jeton
        self.adresse_ip = adresse_ip
        self.session_invalide = False

    def get(self, chemin: str, params: dict[str, Any] | None = None) -> Any:
        return self._requete("GET", chemin, params=params)

    def post(self, chemin: str, corps: Any = None) -> Any:
        return self._requete("POST", chemin, corps=corps)

    def put(self, chemin: str, corps: Any = None) -> Any:
        return self._requete("PUT", chemin, corps=corps)

    def delete(self, chemin: str) -> Any:
        return self._requete("DELETE", chemin)

    def _entetes(self) -> dict[str, str]:
        entetes = {"Accept": "application/json"}
        if self.jeton:
            entetes["Authorization"] = "Bearer " + self.jeton
        if self.adresse_ip:
            entetes["X-Forwarded-For"] = self.adresse_ip
        return entetes

    def _requete(
        self,
        methode: str,
        chemin: str,
        params: dict[str, Any] | None = None,
        corps: Any = None,
    ) -> Any:
        try:
            reponse = self.http.request(
                methode, chemin, params=params, json=corps, headers=self._entetes()
            )
        except httpx.HTTPError:
            raise ErreurApi(0, "RESEAU", MESSAGE_RESEAU) from None
        if reponse.status_code == 204:
            return None
        donnees = _lire_corps(reponse.text)
        if reponse.is_success:
            return donnees
        if reponse.status_code == 401:
            self.session_invalide = True
        raise _construire_erreur(reponse.status_code, donnees)


def _lire_corps(texte: str) -> Any:
    if not texte:
        return None
    try:
        return json.loads(texte)
    except ValueError:
        return texte


def _construire_erreur(statut: int, donnees: Any) -> ErreurApi:
    corps = donnees if isinstance(donnees, dict) else {}
    code = corps.get("code") or f"HTTP_{statut}"
    message = corps.get("message") or f"Erreur {statut}."
    return ErreurApi(statut, str(code), str(message))
