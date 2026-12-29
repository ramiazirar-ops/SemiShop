"""Limitation de debit : un seau a jetons par adresse IP."""

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

INACTIVITE_MAX_SECONDES = 60.0
INTERVALLE_PURGE_SECONDES = 10.0


@dataclass
class Seau:
    """Jetons restants pour une adresse, et date du dernier passage."""

    jetons: float
    dernier_passage: float


class LimiteurDebit:
    """Chaque adresse a un seau de `capacite` jetons, rempli de `debit` jetons par seconde."""

    def __init__(
        self,
        debit: float,
        capacite: float,
        horloge: Callable[[], float] = time.monotonic,
    ) -> None:
        self._debit = debit
        self._capacite = capacite
        self._horloge = horloge
        self._seaux: dict[str, Seau] = {}
        self._verrou = threading.Lock()
        self._derniere_purge = horloge()

    def autoriser(self, adresse: str) -> bool:
        """Prend un jeton dans le seau de l'adresse ; faux si le seau est vide."""
        with self._verrou:
            maintenant = self._horloge()
            self._purger(maintenant)
            seau = self._seaux.get(adresse)
            if seau is None:
                seau = Seau(jetons=self._capacite, dernier_passage=maintenant)
                self._seaux[adresse] = seau
            self._remplir(seau, maintenant)
            if seau.jetons < 1:
                return False
            seau.jetons -= 1
            return True

    def nombre_seaux(self) -> int:
        with self._verrou:
            return len(self._seaux)

    def _remplir(self, seau: Seau, maintenant: float) -> None:
        ecoule = max(0.0, maintenant - seau.dernier_passage)
        seau.jetons = min(self._capacite, seau.jetons + ecoule * self._debit)
        seau.dernier_passage = maintenant

    def _purger(self, maintenant: float) -> None:
        if maintenant - self._derniere_purge < INTERVALLE_PURGE_SECONDES:
            return
        self._derniere_purge = maintenant
        self._seaux = {
            adresse: seau
            for adresse, seau in self._seaux.items()
            if maintenant - seau.dernier_passage <= INACTIVITE_MAX_SECONDES
        }


def adresse_cliente(en_tete_transfert: str | None, adresse_connexion: str | None) -> str:
    """Premiere adresse de X-Forwarded-For si elle existe, sinon adresse de la connexion."""
    if en_tete_transfert:
        premiere = en_tete_transfert.split(",")[0].strip()
        if premiere:
            return premiere
    return adresse_connexion or "inconnue"
