"""Relais des requetes vers les services catalogue et commandes."""

import re
from dataclasses import dataclass
from typing import Annotated
from urllib.parse import quote

import httpx
from fastapi import Depends, Request
from semishop_commun.erreurs import ErreurMetier
from semishop_commun.http_client import client_http
from starlette.responses import Response

from passerelle.config import Configuration

EN_TETE_CLIENT = "X-Client-Id"
TYPE_PAR_DEFAUT = "application/json"
_MOTIF_ENTIER = re.compile(r"[+-]?[0-9]{1,19}")
_LONG_MIN = -(2**63)
_LONG_MAX = 2**63 - 1


def erreur_interne() -> ErreurMetier:
    return ErreurMetier(500, "ERREUR_INTERNE", "Erreur interne de la passerelle.")


def lire_identifiant(valeur: str) -> int:
    """Identifiant numerique d'un chemin ; toute autre valeur est une erreur interne."""
    if not _MOTIF_ENTIER.fullmatch(valeur):
        raise erreur_interne()
    nombre = int(valeur)
    if not _LONG_MIN <= nombre <= _LONG_MAX:
        raise erreur_interne()
    return nombre


def segment(valeur: str) -> str:
    """Valeur placee telle quelle dans un chemin aval (caracteres speciaux encodes)."""
    return quote(valeur, safe="")


def parametres_requete(request: Request) -> list[tuple[str, str]]:
    """Parametres de requete tels que recus, valeurs multiples conservees."""
    return list(request.query_params.multi_items())


async def lire_corps(request: Request) -> bytes:
    """Corps de la requete en octets bruts (vide si absent)."""
    return await request.body()


Corps = Annotated[bytes, Depends(lire_corps)]


class ClientAval:
    """Client d'un service aval : transmet la requete et renvoie sa reponse telle quelle."""

    def __init__(self, client: httpx.Client) -> None:
        self._client = client

    def relayer(
        self,
        methode: str,
        chemin: str,
        *,
        parametres: list[tuple[str, str]] | None = None,
        corps: bytes | None = None,
        type_contenu: str | None = None,
        entetes: dict[str, str] | None = None,
    ) -> Response:
        """Appelle le service aval ; statut, corps et type de contenu sont renvoyes inchanges."""
        en_tetes = dict(entetes or {})
        contenu = corps if corps else None
        if contenu is not None:
            en_tetes["Content-Type"] = type_contenu or TYPE_PAR_DEFAUT
        try:
            reponse = self._client.request(
                methode,
                chemin,
                params=[(nom, valeur) for nom, valeur in parametres] if parametres else None,
                headers=en_tetes,
                content=contenu,
            )
        except httpx.TransportError:
            raise ErreurMetier(
                503, "SERVICE_INDISPONIBLE", "Un service downstream est injoignable."
            ) from None
        en_tetes_reponse = {}
        type_reponse = reponse.headers.get("content-type")
        if type_reponse is not None:
            en_tetes_reponse["content-type"] = type_reponse
        return Response(
            content=reponse.content, status_code=reponse.status_code, headers=en_tetes_reponse
        )


@dataclass
class ClientsAval:
    """Les trois clients HTTP de la passerelle."""

    catalogue: httpx.Client
    commandes: httpx.Client
    boutique: httpx.Client

    def fermer(self) -> None:
        self.catalogue.close()
        self.commandes.close()
        self.boutique.close()


def creer_clients(configuration: Configuration) -> ClientsAval:
    """Clients HTTP reels, avec les delais de la configuration."""
    connexion = configuration.delai_connexion_ms
    lecture = configuration.delai_lecture_ms
    return ClientsAval(
        catalogue=client_http(configuration.catalogue_url, connexion, lecture),
        commandes=client_http(configuration.commandes_url, connexion, lecture),
        boutique=client_http(configuration.boutique_url, connexion, max(lecture, 60000)),
    )


def _catalogue(request: Request) -> ClientAval:
    clients = request.app.state.clients
    assert isinstance(clients, ClientsAval)
    return ClientAval(clients.catalogue)


def _commandes(request: Request) -> ClientAval:
    clients = request.app.state.clients
    assert isinstance(clients, ClientsAval)
    return ClientAval(clients.commandes)


Catalogue = Annotated[ClientAval, Depends(_catalogue)]
Commandes = Annotated[ClientAval, Depends(_commandes)]
