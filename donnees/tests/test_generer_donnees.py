"""Tests unitaires du generateur : determinisme et forme du jeu."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import generer_donnees as gd  # noqa: E402


def test_meme_graine_meme_jeu():
    assert gd.generer_jeu(5, 8, graine=1) == gd.generer_jeu(5, 8, graine=1)


def test_graine_differente_jeu_different():
    assert gd.generer_jeu(5, 8, graine=1) != gd.generer_jeu(5, 8, graine=2)


def test_effectifs():
    jeu = gd.generer_jeu(7, 11)
    assert len(jeu["clients"]) == 7
    assert len(jeu["produits"]) == 11


def test_adresses_fictives_et_uniques():
    emails = [c["email"] for c in gd.generer_clients(30)]
    assert len(set(emails)) == 30
    assert all(e.endswith("@exemple.test") for e in emails)


def test_ecriture_identique_sur_deux_executions(tmp_path):
    a = gd.ecrire_jeu(gd.generer_jeu(), tmp_path / "a.json")
    b = gd.ecrire_jeu(gd.generer_jeu(), tmp_path / "b.json")
    assert a.read_bytes() == b.read_bytes()
