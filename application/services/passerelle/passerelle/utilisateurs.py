"""Comptes de connexion : lecture des fichiers JSON et verification des mots de passe (scrypt)."""

import base64
import hashlib
import hmac
import json
import logging
import os
import secrets
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

journal = logging.getLogger("utilisateurs")

TAILLE_SEL = 16
TAILLE_EMPREINTE = 32
DELAI_RELECTURE_SECONDES = 5.0


@dataclass(frozen=True)
class Compte:
    """Un compte de connexion."""

    email: str
    role: str
    client_id: int
    nom: str
    prenom: str
    mot_de_passe: str


def _calculer(mot_de_passe: str, sel: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(
        mot_de_passe.encode("utf-8"),
        salt=sel,
        n=n,
        r=r,
        p=p,
        dklen=TAILLE_EMPREINTE,
        maxmem=256 * n * r,
    )


def hacher_mot_de_passe(
    mot_de_passe: str, sel: bytes | None = None, n: int = 16384, r: int = 8, p: int = 1
) -> str:
    """Hachage au format scrypt$N$r$p$sel$empreinte (base64 standard)."""
    sel = sel if sel is not None else secrets.token_bytes(TAILLE_SEL)
    empreinte = _calculer(mot_de_passe, sel, n, r, p)
    sel_texte = base64.b64encode(sel).decode("ascii")
    empreinte_texte = base64.b64encode(empreinte).decode("ascii")
    return f"scrypt${n}${r}${p}${sel_texte}${empreinte_texte}"


def verifier_mot_de_passe(mot_de_passe: str, hache: str) -> bool:
    """Vrai si le mot de passe correspond au hachage ; un hachage mal forme ne correspond jamais."""
    morceaux = hache.split("$")
    if len(morceaux) != 6 or morceaux[0] != "scrypt":
        return False
    try:
        n, r, p = int(morceaux[1]), int(morceaux[2]), int(morceaux[3])
        sel = base64.b64decode(morceaux[4], validate=True)
        attendu = base64.b64decode(morceaux[5], validate=True)
        calcule = _calculer(mot_de_passe, sel, n, r, p)
    except ValueError:
        return False
    return hmac.compare_digest(calcule, attendu)


def lire_fichier_comptes(fichier: Path) -> dict[str, Compte]:
    """Lit un fichier de comptes ; les cles du dictionnaire sont les courriels en minuscules."""
    contenu = json.loads(fichier.read_text(encoding="utf-8"))
    comptes: dict[str, Compte] = {}
    for element in contenu:
        compte = Compte(
            email=str(element["email"]),
            role=str(element["role"]),
            client_id=int(element["clientId"]),
            nom=str(element.get("nom", "")),
            prenom=str(element.get("prenom", "")),
            mot_de_passe=str(element["motDePasse"]),
        )
        comptes[compte.email.lower()] = compte
    return comptes


class DepotComptes:
    """Comptes connus de la passerelle : fichier principal et fichier des comptes de charge."""

    def __init__(
        self,
        fichier: Path,
        fichier_charge: Path | None = None,
        actif: bool = True,
        horloge: Callable[[], float] = time.monotonic,
    ) -> None:
        self._actif = actif
        self._fichier_charge = fichier_charge
        self._horloge = horloge
        self._verrou = threading.Lock()
        self._principaux: dict[str, Compte] = {}
        self._charge: dict[str, Compte] = {}
        self._date_charge: int | None = None
        self._derniere_verification = horloge()
        if actif:
            self._principaux = lire_fichier_comptes(fichier)
            self._relire_charge()

    def chercher(self, email: str | None) -> Compte | None:
        """Compte portant ce courriel (comparaison sans casse)."""
        if not self._actif or email is None:
            return None
        self._relire_si_necessaire()
        cle = email.lower()
        return self._principaux.get(cle) or self._charge.get(cle)

    def authentifier(self, email: str, mot_de_passe: str) -> Compte | None:
        """Le compte si le courriel (sans casse) et le mot de passe (avec casse) sont corrects."""
        compte = self.chercher(email)
        if compte is None or not verifier_mot_de_passe(mot_de_passe, compte.mot_de_passe):
            return None
        return compte

    def _relire_si_necessaire(self) -> None:
        if self._fichier_charge is None:
            return
        with self._verrou:
            maintenant = self._horloge()
            if maintenant - self._derniere_verification < DELAI_RELECTURE_SECONDES:
                return
            self._derniere_verification = maintenant
            self._relire_charge()

    def _relire_charge(self) -> None:
        """Relit le fichier des comptes de charge si sa date de modification a change."""
        if self._fichier_charge is None:
            return
        try:
            date = os.stat(self._fichier_charge).st_mtime_ns
        except OSError:
            self._charge = {}
            self._date_charge = None
            return
        if date == self._date_charge:
            return
        try:
            self._charge = lire_fichier_comptes(self._fichier_charge)
            self._date_charge = date
        except (OSError, ValueError, KeyError, TypeError):
            journal.warning("relecture du fichier des comptes de charge impossible")
