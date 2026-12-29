from decimal import Decimal

import pytest
from semishop_commun.erreurs import ErreurMetier

from catalogue import validation as v


def corps(**champs: object) -> bytes:
    base: dict[str, object] = {
        "sku": "TST-1",
        "libelle": "Portable",
        "categorieId": 1,
        "grade": "A",
        "prixHt": 10.5,
    }
    base.update(champs)
    import json

    return json.dumps(base).encode()


def details(octets: bytes) -> list[tuple[str, str]]:
    with pytest.raises(ErreurMetier) as exc:
        v.valider_produit(octets)
    assert exc.value.code == "VALIDATION"
    assert exc.value.message == "Une ou plusieurs valeurs sont invalides."
    return [(d.champ, d.raison) for d in exc.value.details]


def test_produit_valide_applique_les_types() -> None:
    donnees = v.valider_produit(corps(stock="12", garantieMois=12.9, actif="true"))
    assert donnees.prix_ht == Decimal("10.5")
    assert donnees.stock == 12
    assert donnees.garantie_mois == 12
    assert donnees.actif is True
    assert donnees.taux_tva is None


@pytest.mark.parametrize("valeur", ["", "   "])
def test_sku_blanc(valeur: str) -> None:
    assert details(corps(sku=valeur)) == [("sku", "Le sku est obligatoire.")]


def test_sku_trop_long() -> None:
    assert details(corps(sku="x" * 41)) == [("sku", "Le sku ne doit pas depasser 40 caracteres.")]
    assert v.valider_produit(corps(sku="x" * 40)).sku == "x" * 40


def test_libelle_bornes() -> None:
    assert details(corps(libelle=None)) == [("libelle", "Le libelle est obligatoire.")]
    assert details(corps(libelle="x" * 201)) == [
        ("libelle", "Le libelle ne doit pas depasser 200 caracteres.")
    ]
    assert v.valider_produit(corps(libelle="x" * 200)).libelle == "x" * 200


def test_champs_obligatoires_absents_dans_l_ordre() -> None:
    assert details(b"{}") == [
        ("sku", "Le sku est obligatoire."),
        ("libelle", "Le libelle est obligatoire."),
        ("categorieId", "La categorie est obligatoire."),
        ("grade", "Le grade est obligatoire."),
        ("prixHt", "Le prix HT est obligatoire."),
    ]


@pytest.mark.parametrize("grade", ["D", "a", "AB", "", " A"])
def test_grade_invalide(grade: str) -> None:
    assert details(corps(grade=grade)) == [("grade", "Le grade doit valoir A, B ou C.")]


def test_valeurs_negatives() -> None:
    assert details(corps(prixHt=-0.01, tauxTva=-1, stock=-1, garantieMois=-1)) == [
        ("prixHt", "Le prix HT doit etre positif ou nul."),
        ("tauxTva", "Le taux de TVA doit etre positif ou nul."),
        ("stock", "Le stock doit etre positif ou nul."),
        ("garantieMois", "La garantie doit etre positive ou nulle."),
    ]


def test_image_hash_trop_long() -> None:
    assert details(corps(imageHash="a" * 65)) == [
        (
            "imageHash",
            "Le hash d'image (adressage par contenu) ne doit pas depasser 64 caracteres.",
        )
    ]
    assert v.valider_produit(corps(imageHash="a" * 64)).image_hash == "a" * 64


@pytest.mark.parametrize(
    "octets",
    [
        b"",
        b"pas du json",
        b"[]",
        b"null",
        b'"texte"',
        b'{"stock": true}',
        b'{"stock": "x"}',
        b'{"prixHt": "abc"}',
        b'{"actif": "oui"}',
        b'{"categorieId": {}}',
        b'{"stock": 99999999999}',
    ],
)
def test_corps_illisible(octets: bytes) -> None:
    with pytest.raises(ErreurMetier) as exc:
        v.valider_produit(octets)
    assert exc.value.statut == 400
    assert exc.value.code == "CORPS_ILLISIBLE"
    assert exc.value.message == "Le corps de la requete est absent ou mal forme."
    assert exc.value.details == []


def test_nombre_en_texte_pour_un_champ_texte() -> None:
    assert v.valider_produit(corps(sku=123)).sku == "123"


def test_categorie() -> None:
    assert v.valider_categorie(b'{"libelle":"A","slug":"a b"}').slug == "a b"
    with pytest.raises(ErreurMetier) as exc:
        v.valider_categorie(b'{"libelle":"","slug":"' + b"x" * 141 + b'"}')
    assert [(d.champ, d.raison) for d in exc.value.details] == [
        ("libelle", "Le libelle est obligatoire."),
        ("slug", "Le slug ne doit pas depasser 140 caracteres."),
    ]
    with pytest.raises(ErreurMetier) as exc:
        v.valider_categorie(b'{"libelle":"' + b"x" * 121 + b'","slug":" "}')
    assert [(d.champ, d.raison) for d in exc.value.details] == [
        ("libelle", "Le libelle ne doit pas depasser 120 caracteres."),
        ("slug", "Le slug est obligatoire."),
    ]


def test_quantite() -> None:
    assert v.valider_quantite(b'{"quantite": -3}') == -3
    assert v.valider_quantite(b'{"quantite": "4"}') == 4
    with pytest.raises(ErreurMetier) as exc:
        v.valider_quantite(b"{}")
    assert exc.value.details[0].raison == "La quantite est obligatoire."


def test_parametres_de_requete() -> None:
    assert v.lire_entier_optionnel("page", None) is None
    assert v.lire_entier_optionnel("page", "") is None
    assert v.lire_entier_optionnel("page", "3") == 3
    assert v.lire_entier_optionnel("page", "-2") == -2
    assert v.lire_identifiant("id", "42") == 42
    for mauvais in ("x", "1.5", "99999999999"):
        with pytest.raises(ErreurMetier) as exc:
            v.lire_entier_optionnel("page", mauvais)
        assert exc.value.message == "Parametre de type invalide."
        assert (exc.value.details[0].champ, exc.value.details[0].raison) == (
            "page",
            "type attendu incorrect pour la valeur fournie",
        )
    with pytest.raises(ErreurMetier):
        v.lire_identifiant("id", "abc")
