"""Calcule l'empreinte scrypt d'un mot de passe.

Usage :
    python outils/hacher_mot_de_passe.py     (mot de passe saisi, jamais passe en argument)
    echo "mot-de-passe" | python outils/hacher_mot_de_passe.py

Format de sortie : scrypt$<N>$<r>$<p>$<sel en base64>$<empreinte en base64>
"""

import base64
import getpass
import hashlib
import hmac
import os
import sys

N = 16384
R = 8
P = 1
TAILLE_SEL = 16
TAILLE_EMPREINTE = 32


def calculer(motdepasse: str, sel: bytes, n: int = N, r: int = R, p: int = P) -> bytes:
    return hashlib.scrypt(
        motdepasse.encode("utf-8"), salt=sel, n=n, r=r, p=p, dklen=TAILLE_EMPREINTE
    )


def hacher(motdepasse: str, sel: bytes | None = None) -> str:
    """Empreinte au format `scrypt$N$r$p$sel$empreinte` (sel tire au hasard si absent)."""
    if sel is None:
        sel = os.urandom(TAILLE_SEL)
    empreinte = calculer(motdepasse, sel)
    sel_texte = base64.b64encode(sel).decode("ascii")
    empreinte_texte = base64.b64encode(empreinte).decode("ascii")
    return f"scrypt${N}${R}${P}${sel_texte}${empreinte_texte}"


def verifier(motdepasse: str, hache: str) -> bool:
    """Vrai si le mot de passe correspond a l'empreinte."""
    morceaux = hache.split("$")
    if len(morceaux) != 6 or morceaux[0] != "scrypt":
        return False
    n, r, p = int(morceaux[1]), int(morceaux[2]), int(morceaux[3])
    sel = base64.b64decode(morceaux[4])
    attendue = base64.b64decode(morceaux[5])
    return hmac.compare_digest(calculer(motdepasse, sel, n, r, p), attendue)


def lire_motdepasse() -> str:
    if sys.stdin.isatty():
        return getpass.getpass("Mot de passe : ")
    return sys.stdin.readline().rstrip("\r\n")


def main() -> int:
    motdepasse = lire_motdepasse()
    if motdepasse == "":
        print("Mot de passe vide : rien a hacher.", file=sys.stderr)
        return 1
    print(hacher(motdepasse))
    return 0


if __name__ == "__main__":
    sys.exit(main())
