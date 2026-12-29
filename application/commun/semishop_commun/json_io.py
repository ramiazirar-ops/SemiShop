"""Lecture et ecriture JSON : les nombres decimaux sont des `Decimal`, jamais des `float`."""

import json
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import simplejson
from starlette.responses import Response


def _constante_refusee(nom: str) -> Any:
    raise ValueError(f"Constante JSON non autorisee : {nom}")


def lire_json(octets: bytes) -> Any:
    """Decode un corps JSON ; les nombres a virgule deviennent des `Decimal`.

    Leve `ValueError` si le contenu est vide ou n'est pas du JSON valide.
    """
    return json.loads(octets, parse_float=Decimal, parse_constant=_constante_refusee)


class JsonReponse(Response):
    """Reponse JSON compacte (sans espace), cles dans l'ordre d'insertion, `Decimal` exacts."""

    media_type = "application/json"

    def render(self, content: Any) -> bytes:
        texte = simplejson.dumps(
            content,
            use_decimal=True,
            sort_keys=False,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
        )
        return texte.encode("utf-8")


def formater_instant(dt: datetime) -> str:
    """Instant en ISO-8601 UTC avec suffixe Z ; fraction de 0, 3 ou 6 chiffres selon la valeur."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    dt = dt.astimezone(UTC)
    base = (
        f"{dt.year:04d}-{dt.month:02d}-{dt.day:02d}T{dt.hour:02d}:{dt.minute:02d}:{dt.second:02d}"
    )
    if dt.microsecond == 0:
        fraction = ""
    elif dt.microsecond % 1000 == 0:
        fraction = f".{dt.microsecond // 1000:03d}"
    else:
        fraction = f".{dt.microsecond:06d}"
    return base + fraction + "Z"
