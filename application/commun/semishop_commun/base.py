"""Acces a PostgreSQL : pool de connexions et transaction par requete."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Annotated

from fastapi import Depends
from psycopg import Connection
from psycopg.rows import DictRow, dict_row
from psycopg_pool import ConnectionPool

DELAI_ATTENTE_POOL = 5.0

_pool: ConnectionPool[Connection[DictRow]] | None = None


def creer_pool(url: str, user: str, password: str, max: int) -> ConnectionPool[Connection[DictRow]]:
    """Ouvre le pool de connexions du service et le memorise pour `transaction()`.

    `url` est une adresse libpq sans identifiants ; les lignes lues sont des dictionnaires.
    """
    global _pool
    pool: ConnectionPool[Connection[DictRow]] = ConnectionPool(
        conninfo=url,
        kwargs={"user": user, "password": password, "row_factory": dict_row},
        min_size=1,
        max_size=max,
        timeout=DELAI_ATTENTE_POOL,
        check=ConnectionPool.check_connection,
        open=False,
    )
    pool.open()
    _pool = pool
    return pool


def pool_courant() -> ConnectionPool[Connection[DictRow]]:
    if _pool is None:
        raise RuntimeError("Le pool de connexions n'est pas ouvert : appeler creer_pool d'abord.")
    return _pool


def fermer_pool() -> None:
    """Ferme le pool memorise (arret du service)."""
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None


@contextmanager
def transaction() -> Iterator[Connection[DictRow]]:
    """Une connexion du pool pour un bloc : `commit` en sortie normale, `rollback` sur exception."""
    with pool_courant().connection() as connexion:
        yield connexion


def connexion() -> Iterator[Connection[DictRow]]:
    """Dependance FastAPI : une connexion et une transaction pour toute la requete."""
    with transaction() as ouverte:
        yield ouverte


# A utiliser dans les routes : `def lister(conn: Connexion): ...`. La portee `function`
# valide la transaction des que la route a rendu sa reponse, avant l'envoi au client.
Connexion = Annotated[Connection[DictRow], Depends(connexion, scope="function")]


def base_disponible() -> bool:
    """Vrai si la base repond a une requete simple (sonde de sante)."""
    with transaction() as ouverte:
        ouverte.execute("SELECT 1")
    return True
