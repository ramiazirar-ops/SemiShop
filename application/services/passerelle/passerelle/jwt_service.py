"""Emission, verification et revocation des jetons JWT (HS256)."""

import hashlib
import threading
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import jwt


@dataclass(frozen=True)
class Identite:
    """Ce que le jeton dit de l'appelant."""

    email: str
    role: str
    client_id: int
    jti: str | None
    expire_a: int


class ServiceJwt:
    """Cree et verifie les jetons ; garde la liste des jetons deconnectes."""

    def __init__(
        self,
        secret: str,
        validite_secondes: int,
        horloge: Callable[[], float] = time.time,
    ) -> None:
        self._cle = hashlib.sha256(secret.encode("utf-8")).digest()
        self._validite = validite_secondes
        self._horloge = horloge
        self._revoques: dict[str, int] = {}
        self._verrou = threading.Lock()

    def generer(self, email: str, role: str, client_id: int) -> str:
        """Jeton signe portant le courriel, le role et l'identifiant client."""
        maintenant = int(self._horloge())
        contenu = {
            "sub": email,
            "role": role,
            "clientId": client_id,
            "iat": maintenant,
            "exp": maintenant + self._validite,
            "jti": str(uuid.uuid4()),
        }
        return jwt.encode(contenu, self._cle, algorithm="HS256")

    def authentifier(self, jeton: str) -> Identite | None:
        """Identite portee par un jeton valide, sinon None (signature, expiration, revocation)."""
        contenu = self._decoder(jeton)
        if contenu is None:
            return None
        identite = self._extraire_identite(contenu)
        if identite is None or self.est_revoque(identite.jti):
            return None
        return identite

    def revoquer(self, identite: Identite) -> None:
        """Le jeton de cette identite n'est plus accepte."""
        if identite.jti is None:
            return
        with self._verrou:
            maintenant = self._horloge()
            self._revoques = {j: e for j, e in self._revoques.items() if e > maintenant}
            self._revoques[identite.jti] = identite.expire_a

    def est_revoque(self, jti: str | None) -> bool:
        if jti is None:
            return False
        with self._verrou:
            return jti in self._revoques

    def _decoder(self, jeton: str) -> dict[str, Any] | None:
        try:
            contenu = jwt.decode(
                jeton,
                self._cle,
                algorithms=["HS256"],
                options={"verify_exp": False, "verify_iat": False},
            )
        except jwt.PyJWTError:
            return None
        expiration = contenu.get("exp")
        if isinstance(expiration, int | float) and expiration <= self._horloge():
            return None
        return dict(contenu)

    def _extraire_identite(self, contenu: dict[str, Any]) -> Identite | None:
        email = contenu.get("sub")
        role = contenu.get("role")
        client_id = contenu.get("clientId")
        if not isinstance(email, str) or not isinstance(role, str):
            return None
        if isinstance(client_id, bool) or not isinstance(client_id, int | float):
            return None
        jti = contenu.get("jti")
        expiration = contenu.get("exp")
        return Identite(
            email=email,
            role=role,
            client_id=int(client_id),
            jti=jti if isinstance(jti, str) else None,
            expire_a=int(expiration) if isinstance(expiration, int | float) else 0,
        )
