"""Lecture des variables d'environnement du projet.

Les valeurs viennent du fichier .env (copie de .env.example) ou de
l'environnement du processus (integration continue). Une variable deja
presente dans l'environnement n'est pas ecrasee par le fichier .env.

L'adresse, les adresses e-mail et les mots de passe de recette ont une valeur
par defaut, publique : tout fonctionne sans fichier .env. Le fichier .env ne
sert qu'a changer une valeur.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parent.parent
A_RENSEIGNER = "a-renseigner"

DEFAUTS = {
    "SEMISHOP_URL": "http://localhost",
    "SEMISHOP_CLIENT_EMAIL": "client.un@exemple.test",
    "SEMISHOP_CLIENT_MDP": "Recette-Un-2026",
    "SEMISHOP_CLIENT2_EMAIL": "client.deux@exemple.test",
    "SEMISHOP_CLIENT2_MDP": "Recette-Deux-2026",
    "SEMISHOP_GESTIONNAIRE_EMAIL": "gestionnaire@exemple.test",
    "SEMISHOP_GESTIONNAIRE_MDP": "Recette-Gestion-2026",
}

load_dotenv(RACINE / ".env")


class ParametreManquant(RuntimeError):
    """Une variable obligatoire est absente ou vaut encore a-renseigner."""


def lire(nom, defaut=None):
    if defaut is None:
        defaut = DEFAUTS.get(nom, A_RENSEIGNER)
    valeur = os.environ.get(nom, "").strip()
    return valeur if valeur else defaut


def exiger(*noms):
    """Leve ParametreManquant si l'une des variables n'est pas renseignee."""
    manquants = [n for n in noms if lire(n) == A_RENSEIGNER]
    if manquants:
        raise ParametreManquant(
            "Variables a renseigner dans .env : " + ", ".join(manquants)
        )


def url_application():
    return lire("SEMISHOP_URL").rstrip("/")


def url_api():
    return url_application() + "/api"


def compte(role):
    """Retourne (email, mot de passe) pour 'client', 'client2' ou 'gestionnaire'."""
    prefixe = "SEMISHOP_" + role.upper()
    return lire(prefixe + "_EMAIL"), lire(prefixe + "_MDP")


def navigateur():
    return lire("SEMISHOP_NAVIGATEUR", "chrome").lower()


def sans_affichage():
    return lire("SEMISHOP_SANS_AFFICHAGE", "true").lower() == "true"
