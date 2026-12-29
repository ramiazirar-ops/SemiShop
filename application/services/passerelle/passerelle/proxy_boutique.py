"""Proxy inverse : tout ce que la passerelle ne traite pas est transmis a la boutique."""

import httpx
from fastapi import APIRouter, Request
from starlette.background import BackgroundTask
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.responses import Response, StreamingResponse
from starlette.routing import Match

from passerelle.limiteur import adresse_cliente
from passerelle.relais import ClientsAval

routeur = APIRouter()

PREFIXES_LOCAUX = ("/api", "/actuator", "/v3/api-docs", "/swagger-ui")
PREFIXES_NON_ROUTES = ("/api/admin",)
ENTETES_NON_TRANSMIS = {
    "host",
    "content-length",
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailer",
    "transfer-encoding",
    "upgrade",
    "x-forwarded-for",
    "accept-encoding",
}
ENTETES_REPONSE_CONSERVES = ("cache-control", "set-cookie", "location")
METHODES = ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"]


def est_chemin_local(chemin: str) -> bool:
    """Vrai pour les chemins que la passerelle traite elle-meme."""
    return chemin.startswith(PREFIXES_LOCAUX)


def statut_route_inconnue(request: Request) -> int:
    """405 si le chemin existe avec une autre methode, sinon 404 (toujours 404 au back-office)."""
    if request.url.path.startswith(PREFIXES_NON_ROUTES):
        return 404
    for route in request.app.router.routes:
        if getattr(route, "path", None) == "/{chemin:path}":
            continue
        if route.matches(request.scope)[0] == Match.PARTIAL:
            return 405
    return 404


def _entetes_vers_boutique(request: Request, adresse: str) -> dict[str, str]:
    entetes = {
        nom: valeur
        for nom, valeur in request.headers.items()
        if nom.lower() not in ENTETES_NON_TRANSMIS
    }
    entetes["x-forwarded-for"] = adresse
    entetes["accept-encoding"] = "identity"
    return entetes


def _url_boutique(client: httpx.Client, request: Request) -> httpx.URL:
    chemin = request.scope.get("raw_path") or request.url.path.encode("utf-8")
    requete = request.scope.get("query_string", b"")
    brut = chemin + (b"?" + requete if requete else b"")
    return client.base_url.copy_with(raw_path=brut)


def _transmettre(client: httpx.Client, request: Request, corps: bytes) -> Response:
    source = request.client.host if request.client else None
    adresse = adresse_cliente(request.headers.get("x-forwarded-for"), source)
    envoi = client.build_request(
        request.method,
        _url_boutique(client, request),
        headers=_entetes_vers_boutique(request, adresse),
        content=corps or None,
    )
    try:
        reponse = client.send(envoi, stream=True)
    except httpx.TransportError:
        return Response(
            content=b"Bad Gateway", status_code=502, headers={"content-type": "text/plain"}
        )
    resultat = StreamingResponse(
        reponse.iter_bytes(),
        status_code=reponse.status_code,
        background=BackgroundTask(reponse.close),
    )
    type_contenu = reponse.headers.get("content-type")
    if type_contenu is not None:
        resultat.headers["content-type"] = type_contenu
    for nom in ENTETES_REPONSE_CONSERVES:
        for valeur in reponse.headers.get_list(nom):
            resultat.headers.append(nom, valeur)
    return resultat


@routeur.api_route("/{chemin:path}", methods=METHODES, include_in_schema=False)
async def relayer_vers_boutique(request: Request) -> Response:
    if est_chemin_local(request.url.path):
        raise HTTPException(status_code=statut_route_inconnue(request))
    clients = request.app.state.clients
    assert isinstance(clients, ClientsAval)
    corps = await request.body()
    return await run_in_threadpool(_transmettre, clients.boutique, request, corps)
