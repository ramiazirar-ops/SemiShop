from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from semishop_commun.json_io import JsonReponse, formater_instant, lire_json


def test_lire_json_decimaux_exacts() -> None:
    donnees = lire_json(b'{"prix": 12.50, "taux": 0.200, "n": 3}')
    assert donnees["prix"] == Decimal("12.50")
    assert str(donnees["taux"]) == "0.200"
    assert isinstance(donnees["n"], int)


@pytest.mark.parametrize("contenu", [b"", b"   ", b"{abc", b"\xff\xfe", b"NaN"])
def test_lire_json_invalide(contenu: bytes) -> None:
    with pytest.raises(ValueError):
        lire_json(contenu)


def test_reponse_compacte_sans_tri_et_decimaux() -> None:
    reponse = JsonReponse({"z": Decimal("549.00"), "a": [1, {"b": Decimal("0.200")}], "n": None})
    assert reponse.body == b'{"z":549.00,"a":[1,{"b":0.200}],"n":null}'
    assert reponse.headers["content-type"] == "application/json"


def test_reponse_garde_les_accents() -> None:
    assert JsonReponse({"m": "e\u0301t\u00e9"}).body.decode("utf-8") == '{"m":"e\u0301t\u00e9"}'


@pytest.mark.parametrize(
    ("instant", "attendu"),
    [
        (datetime(2026, 12, 4, 10, 15, 30, tzinfo=UTC), "2026-12-04T10:15:30Z"),
        (datetime(2026, 12, 4, 10, 15, 30, 120000, tzinfo=UTC), "2026-12-04T10:15:30.120Z"),
        (datetime(2026, 12, 4, 10, 15, 30, 123456, tzinfo=UTC), "2026-12-04T10:15:30.123456Z"),
        (datetime(2026, 12, 4, 10, 15, 30, 1), "2026-12-04T10:15:30.000001Z"),
        (datetime(2026, 12, 4, 10, 15, 30, 5000), "2026-12-04T10:15:30.005Z"),
    ],
)
def test_formater_instant(instant: datetime, attendu: str) -> None:
    assert formater_instant(instant) == attendu


def test_formater_instant_convertit_en_utc() -> None:
    paris = timezone(timedelta(hours=1))
    assert formater_instant(datetime(2026, 12, 4, 11, 0, 0, tzinfo=paris)) == "2026-12-04T10:00:00Z"
