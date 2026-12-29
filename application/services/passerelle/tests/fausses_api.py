"""Doubles des services catalogue, commandes et boutique, branches sur des transports httpx."""

import json
import re
from collections.abc import Callable

import httpx

from passerelle.relais import ClientsAval

PRODUIT = (
    b'{"id":1,"sku":"NS-LAP-0001","libelle":"Portable","description":null,"categorieId":1,'
    b'"grade":"A","prixHt":549.00,"tauxTva":0.200,"stock":5,"actif":true,'
    b'"garantieMois":12,"imageHash":null}'
)
COMMANDE = (
    b'{"reference":"NS-2026-000001","statut":"VALIDEE","montantHt":10.00,'
    b'"montantTva":2.00,"montantTtc":12.00,"dateCreation":"2026-12-04T10:15:30Z",'
    b'"dateMaj":"2026-12-04T10:15:30Z","lignes":[]}'
)
JSON = {"content-type": "application/json"}


def _json(statut: int, corps: bytes, **entetes: str) -> httpx.Response:
    return httpx.Response(statut, content=corps, headers={**JSON, **entetes})


class FausseApi:
    """Enregistre les requetes recues et repond comme les services reels."""

    def __init__(self) -> None:
        self.requetes: list[tuple[str, httpx.Request]] = []
        self.panne = False

    def derniere(self, service: str) -> httpx.Request:
        return [r for s, r in self.requetes if s == service][-1]

    def services_appeles(self) -> list[str]:
        return [s for s, _ in self.requetes]

    def clients(self) -> ClientsAval:
        return ClientsAval(
            catalogue=self._client("catalogue", self._catalogue),
            commandes=self._client("commandes", self._commandes),
            boutique=self._client("boutique", self._boutique),
        )

    def _client(
        self, nom: str, traitement: Callable[[httpx.Request], httpx.Response]
    ) -> httpx.Client:
        def transport(requete: httpx.Request) -> httpx.Response:
            self.requetes.append((nom, requete))
            if self.panne:
                raise httpx.ConnectError("service arrete", request=requete)
            return traitement(requete)

        return httpx.Client(base_url=f"http://{nom}", transport=httpx.MockTransport(transport))

    def _catalogue(self, requete: httpx.Request) -> httpx.Response:
        chemin = requete.url.path
        if chemin == "/produits" and requete.method == "GET":
            return _json(200, b'{"contenu":[' + PRODUIT + b'],"page":0,  "taille":20,"total":1}\n')
        if re.fullmatch(r"/produits/\d+", chemin) and requete.method in ("GET", "PUT"):
            if chemin.endswith("/404"):
                return _json(404, b"{}")
            return _json(200, PRODUIT, **{"x-aval": "non transmis"})
        if requete.method == "DELETE":
            return httpx.Response(204)
        if chemin == "/categories" and requete.method == "GET":
            return _json(
                200, b'[{"id":1,"libelle":"Portables","slug":"portables","parentId":null}]'
            )
        if chemin in ("/produits", "/categories") and requete.method == "POST":
            return _json(201, requete.content)
        return httpx.Response(404, content=b"inconnu")

    def _commandes(self, requete: httpx.Request) -> httpx.Response:
        chemin = requete.url.path
        if chemin == "/panier/lignes" and requete.method == "POST":
            if b"409" in requete.content:
                corps = b'{"code":"STOCK_INSUFFISANT","message":"Stock insuffisant.","details":[]}'
                return _json(409, corps)
            return _json(201, COMMANDE)
        if chemin.startswith("/panier/lignes/") and requete.method == "DELETE":
            return httpx.Response(204)
        if chemin.startswith("/commandes/") and chemin.endswith("/paiement"):
            return _json(200, json.dumps({"echo": chemin}).encode("utf-8"))
        if chemin.startswith("/commandes/"):
            return _json(200, json.dumps({"echo": chemin}).encode("utf-8"))
        if chemin == "/commandes" and requete.method == "GET":
            return _json(200, b"[" + COMMANDE + b"]")
        if chemin == "/admin/commandes":
            return _json(200, b"[" + COMMANDE + b"]")
        return _json(200, COMMANDE)

    def _boutique(self, requete: httpx.Request) -> httpx.Response:
        chemin = requete.url.path
        if chemin == "/ailleurs":
            return httpx.Response(302, headers={"location": "/catalogue", "x-interne": "1"})
        if chemin == "/echo":
            return httpx.Response(
                200, content=requete.content, headers={"content-type": "text/plain"}
            )
        entetes = httpx.Headers(
            [
                ("content-type", "text/html; charset=utf-8"),
                ("cache-control", "no-store"),
                ("set-cookie", "semishop_token=a; Path=/"),
                ("set-cookie", "semishop_role=CLIENT; Path=/"),
                ("x-interne", "1"),
            ]
        )
        return httpx.Response(200, content=b"<html>boutique</html>", headers=entetes)
