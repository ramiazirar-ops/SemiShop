import importlib.util
import io
import sys
from pathlib import Path
from types import ModuleType

import pytest

CHEMIN = Path(__file__).resolve().parents[2] / "outils" / "hacher_mot_de_passe.py"


def charger() -> ModuleType:
    spec = importlib.util.spec_from_file_location("hacher_mot_de_passe", CHEMIN)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


outil = charger()


def test_format_et_verification() -> None:
    hache = outil.hacher("valeur-de-test")
    morceaux = hache.split("$")
    assert morceaux[:4] == ["scrypt", "16384", "8", "1"]
    assert len(morceaux) == 6
    assert outil.verifier("valeur-de-test", hache)
    assert not outil.verifier("autre-valeur", hache)


def test_sel_different_a_chaque_appel() -> None:
    assert outil.hacher("x") != outil.hacher("x")


def test_sel_impose_donne_une_empreinte_stable() -> None:
    sel = bytes(range(16))
    assert outil.hacher("x", sel) == outil.hacher("x", sel)


def test_format_invalide() -> None:
    assert not outil.verifier("x", "texte-quelconque")
    assert not outil.verifier("x", "bcrypt$1$2$3$a$b")


def test_lecture_sur_l_entree_standard(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("valeur-de-test\n"))
    assert outil.main() == 0
    sortie = capsys.readouterr().out.strip()
    assert outil.verifier("valeur-de-test", sortie)


def test_mot_de_passe_vide(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("\n"))
    assert outil.main() == 1
