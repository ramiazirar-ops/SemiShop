"""Client HTTP synchrone vers les autres services."""

from http.cookiejar import CookieJar, DefaultCookiePolicy

import httpx

from semishop_commun.journaux import EN_TETE_TRACE, identifiant_trace


def _propager_trace(requete: httpx.Request) -> None:
    trace = identifiant_trace()
    if trace and EN_TETE_TRACE not in requete.headers:
        requete.headers[EN_TETE_TRACE] = trace


def _sans_memoire_de_cookies() -> CookieJar:
    """Jar qui refuse tout cookie : le client est partage entre les utilisateurs."""
    return CookieJar(policy=DefaultCookiePolicy(allowed_domains=[]))


def client_http(base_url: str, connexion_ms: int, lecture_ms: int) -> httpx.Client:
    """Client httpx avec delais de connexion et de lecture ; propage l'identifiant de trace.

    Le client ne garde aucun cookie recu : chaque requete ne porte que les en-tetes
    que l'appelant lui donne.
    """
    delais = httpx.Timeout(
        connect=connexion_ms / 1000,
        read=lecture_ms / 1000,
        write=lecture_ms / 1000,
        pool=lecture_ms / 1000,
    )
    return httpx.Client(
        base_url=base_url,
        timeout=delais,
        cookies=_sans_memoire_de_cookies(),
        event_hooks={"request": [_propager_trace]},
    )
