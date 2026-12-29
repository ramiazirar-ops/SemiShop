from boutique import formats


def test_format_euro_avec_milliers():
    assert formats.format_euro(1234.56) == "1\u202f234,56\u00a0\u20ac"


def test_format_euro_arrondi_moitie_vers_le_haut():
    assert formats.format_euro(2.675) == "2,68\u00a0\u20ac"
    assert formats.format_euro(0.005) == "0,01\u00a0\u20ac"


def test_format_euro_nombre_entier_et_negatif():
    assert formats.format_euro(549) == "549,00\u00a0\u20ac"
    assert formats.format_euro(-12.5) == "-12,50\u00a0\u20ac"


def test_format_euro_valeur_non_numerique():
    assert formats.format_euro(None) == "-"
    assert formats.format_euro("abc") == "-"
    assert formats.format_euro(float("inf")) == "-"


def test_ttc_depuis_ht_avec_taux_du_produit():
    assert formats.ttc_depuis_ht(100.0, 0.055) == 100.0 * 1.055


def test_ttc_depuis_ht_taux_par_defaut():
    assert formats.ttc_depuis_ht(100.0, None) == 100.0 * 1.2


def test_format_date_fuseau_paris():
    assert formats.format_date("2026-12-04T10:15:30Z") == "04/12/2026"
    assert formats.format_date("2026-12-04T23:30:00.123456Z") == "05/12/2026"


def test_format_date_absente_ou_invalide():
    assert formats.format_date(None) == "-"
    assert formats.format_date("pas une date") == "-"


def test_grade_connu_et_inconnu():
    connu = formats.decrire_grade("a")
    assert (connu.classe, connu.lettre, connu.texte_cache) == ("A", "A", "Grade A : Comme neuf")
    inconnu = formats.decrire_grade("Z")
    assert (inconnu.classe, inconnu.lettre) == ("x", "?")
    assert inconnu.texte_cache == "Grade inconnu : Grade inconnu"


def test_statut():
    assert formats.decrire_statut("PAYEE") == ("PAYEE", "Payee")
    assert formats.decrire_statut("") == ("", "-")
    assert formats.decrire_statut("AUTRE") == ("AUTRE", "AUTRE")


def test_url_photo():
    assert formats.url_photo("abc", "/products") == "/products/abc.jpg"
    assert formats.url_photo("", "/products") is None


def test_image_substitution_initiales():
    image = formats.image_substitution("Portable pro vingt")
    assert image.startswith("data:image/svg+xml;charset=utf-8,")
    assert "PPV" in image
    assert "%3EN%3C" in formats.image_substitution("")
    assert "%3ENS%3C" in formats.image_substitution("   ")


def test_image_substitution_echappe_le_xml():
    assert "%26amp%3B" in formats.image_substitution("& test")


def test_numeros_pages():
    assert formats.numeros_pages(0, 3) == [1, 2, 3]
    assert formats.numeros_pages(0, 10) == [1, 2, None, 10]
    assert formats.numeros_pages(5, 10) == [1, None, 5, 6, 7, None, 10]


def test_slugify():
    assert formats.slugify("Ecrans & Accessoires") == "ecrans-accessoires"
    assert formats.slugify("  Téléphones  ") == "telephones"


def test_nombre_comme_javascript():
    assert formats.nombre("12.5") == 12.5
    assert formats.nombre("abc") is None


def test_nombres_en_json():
    assert formats.valeur_json(549.0) == 549
    assert isinstance(formats.valeur_json(549.0), int)
    assert formats.valeur_json(0.2) == 0.2
    assert formats.chaine_nombre(0.2) == "0.2"
    assert formats.chaine_nombre(12.0) == "12"
