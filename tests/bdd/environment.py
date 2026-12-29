"""Crochets Behave : prepare l'acces a l'application pour toutes les etapes."""

import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

import requests  # noqa: E402

from config import parametres  # noqa: E402


def before_all(context):
    context.url_api = parametres.url_api()
    context.session = requests.Session()
    context.session.headers.update({"Accept": "application/json"})
    context.delai = 10


def after_all(context):
    context.session.close()
