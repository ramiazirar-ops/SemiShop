import json
from pathlib import Path

from passerelle.config import DOSSIER_PAQUET
from passerelle.utilisateurs import (
    DepotComptes,
    hacher_mot_de_passe,
    lire_fichier_comptes,
    verifier_mot_de_passe,
)


class Horloge:
    def __init__(self) -> None:
        self.instant = 0.0

    def __call__(self) -> float:
        return self.instant


def compte(email: str, client_id: int, mot_de_passe: str) -> dict[str, object]:
    return {
        "email": email,
        "role": "CLIENT",
        "clientId": client_id,
        "nom": "Nom",
        "prenom": "Prenom",
        "motDePasse": hacher_mot_de_passe(mot_de_passe, n=1024),
    }


def test_le_hachage_a_le_format_du_contrat() -> None:
    hache = hacher_mot_de_passe("valeur-de-test")
    morceaux = hache.split("$")
    assert morceaux[:4] == ["scrypt", "16384", "8", "1"]
    assert len(morceaux) == 6


def test_deux_hachages_du_meme_mot_de_passe_different() -> None:
    assert hacher_mot_de_passe("valeur") != hacher_mot_de_passe("valeur")


def test_verification_du_mot_de_passe() -> None:
    hache = hacher_mot_de_passe("Valeur-de-test", n=1024)
    assert verifier_mot_de_passe("Valeur-de-test", hache)
    assert not verifier_mot_de_passe("valeur-de-test", hache)


def test_un_hachage_mal_forme_ne_correspond_jamais() -> None:
    assert not verifier_mot_de_passe("x", "clair")
    assert not verifier_mot_de_passe("x", "scrypt$a$b$c$d$e")
    assert not verifier_mot_de_passe("x", "scrypt$16384$8$1$%%%$%%%")


def test_le_fichier_livre_ne_contient_aucun_mot_de_passe_en_clair() -> None:
    comptes = lire_fichier_comptes(DOSSIER_PAQUET / "utilisateurs.json")
    roles = sorted(c.role for c in comptes.values())
    assert roles == ["CLIENT", "CLIENT", "GESTIONNAIRE"]
    for c in comptes.values():
        assert c.email.endswith("@exemple.test")
        assert c.mot_de_passe.startswith("scrypt$16384$8$1$")


def test_l_adresse_est_comparee_sans_casse_et_le_mot_de_passe_avec_casse(tmp_path: Path) -> None:
    fichier = tmp_path / "comptes.json"
    fichier.write_text(json.dumps([compte("Client.Un@exemple.test", 1, "Mdp")]), encoding="utf-8")
    depot = DepotComptes(fichier)
    assert depot.authentifier("CLIENT.UN@EXEMPLE.TEST", "Mdp") is not None
    assert depot.authentifier("client.un@exemple.test", "mdp") is None
    assert depot.authentifier("inconnu@exemple.test", "Mdp") is None


def test_hors_profil_de_developpement_aucun_compte(tmp_path: Path) -> None:
    fichier = tmp_path / "comptes.json"
    fichier.write_text(json.dumps([compte("client.un@exemple.test", 1, "Mdp")]), encoding="utf-8")
    depot = DepotComptes(fichier, actif=False)
    assert depot.authentifier("client.un@exemple.test", "Mdp") is None


def test_les_comptes_de_charge_sont_relus_quand_le_fichier_change(tmp_path: Path) -> None:
    principal = tmp_path / "comptes.json"
    charge = tmp_path / "charge.json"
    principal.write_text(json.dumps([compte("client.un@exemple.test", 1, "Mdp")]), encoding="utf-8")
    horloge = Horloge()
    depot = DepotComptes(principal, charge, horloge=horloge)
    assert depot.chercher("client0003@exemple.test") is None

    charge.write_text(json.dumps([compte("client0003@exemple.test", 3, "Mdp")]), encoding="utf-8")
    assert depot.chercher("client0003@exemple.test") is None  # moins de 5 secondes
    horloge.instant += 6
    trouve = depot.chercher("client0003@exemple.test")
    assert trouve is not None
    assert trouve.client_id == 3
    assert depot.chercher("client.un@exemple.test") is not None


def test_un_fichier_de_charge_illisible_conserve_les_comptes_precedents(tmp_path: Path) -> None:
    principal = tmp_path / "comptes.json"
    charge = tmp_path / "charge.json"
    principal.write_text("[]", encoding="utf-8")
    charge.write_text(json.dumps([compte("client0003@exemple.test", 3, "Mdp")]), encoding="utf-8")
    horloge = Horloge()
    depot = DepotComptes(principal, charge, horloge=horloge)
    charge.write_text("[ pas du json", encoding="utf-8")
    horloge.instant += 6
    assert depot.chercher("client0003@exemple.test") is not None
