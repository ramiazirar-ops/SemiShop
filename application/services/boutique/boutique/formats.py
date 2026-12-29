"""Formats d'affichage : montants, dates, grades, statuts, images, pagination."""

import math
import unicodedata
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any
from urllib.parse import quote
from zoneinfo import ZoneInfo

ESPACE_FINE = "\u202f"
ESPACE_INSECABLE = "\u00a0"
SYMBOLE_EURO = "\u20ac"

LIBELLE_GRADE = {"A": "Comme neuf", "B": "Bon etat", "C": "Etat correct"}

LIBELLE_STATUT = {
    "PANIER": "Panier",
    "VALIDEE": "Validee",
    "PAYEE": "Payee",
    "PREPAREE": "Preparee",
    "EXPEDIEE": "Expediee",
    "LIVREE": "Livree",
    "ANNULEE": "Annulee",
}


def en_nombre(valeur: Any) -> float | None:
    """Convertit une valeur en nombre a virgule, ou None si ce n'est pas un nombre."""
    if valeur is None:
        return None
    try:
        return float(valeur)
    except (TypeError, ValueError):
        return None


def format_euro(montant: Any) -> str:
    """Montant en euros : 1 234,56 EUR avec espace fine, espace insecable et symbole."""
    nombre = en_nombre(montant)
    if nombre is None or not math.isfinite(nombre):
        return "-"
    arrondi = Decimal(repr(nombre)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    signe = "-" if arrondi < 0 else ""
    entier, decimales = f"{abs(arrondi):.2f}".split(".")
    groupes = f"{int(entier):,}".replace(",", ESPACE_FINE)
    return f"{signe}{groupes},{decimales}{ESPACE_INSECABLE}{SYMBOLE_EURO}"


def ttc_depuis_ht(prix_ht: Any, taux_tva: Any = None, tva_defaut: float = 0.2) -> float:
    """Prix TTC a partir du prix HT et d'un taux de TVA (taux par defaut si absent)."""
    taux = tva_defaut if taux_tva is None else float(taux_tva)
    return float(prix_ht) * (1 + taux)


def format_date(iso: Any, fuseau: str = "Europe/Paris") -> str:
    """Date courte jj/mm/aaaa dans le fuseau de la boutique ; `-` si absente ou invalide."""
    if not iso:
        return "-"
    try:
        instant = datetime.fromisoformat(str(iso))
    except ValueError:
        return "-"
    if instant.tzinfo is None:
        instant = instant.replace(tzinfo=UTC)
    return instant.astimezone(ZoneInfo(fuseau)).strftime("%d/%m/%Y")


@dataclass(frozen=True)
class Grade:
    classe: str
    lettre: str
    texte_cache: str
    libelle_long: str


def decrire_grade(valeur: Any) -> Grade:
    """Elements d'affichage d'une pastille de grade."""
    grade = str(valeur or "").upper()
    connu = grade in LIBELLE_GRADE
    libelle = LIBELLE_GRADE.get(grade, "Grade inconnu")
    nom = grade if connu else "inconnu"
    return Grade(
        classe=grade if connu else "x",
        lettre=grade if connu else "?",
        texte_cache=f"Grade {nom} : {libelle}",
        libelle_long=f"Grade {grade} - {libelle}",
    )


def decrire_statut(valeur: Any) -> tuple[str, str]:
    """Classe CSS et libelle d'un badge de statut de commande."""
    statut = str(valeur or "").upper()
    return statut, LIBELLE_STATUT.get(statut) or statut or "-"


def url_photo(image_hash: str | None, base_produits: str = "/products") -> str | None:
    """Adresse de la photo d'un produit, ou None s'il n'a pas de photo."""
    return f"{base_produits}/{image_hash}.jpg" if image_hash else None


def _echapper_xml(texte: str) -> str:
    return (
        texte.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    )


def image_substitution(libelle: str | None) -> str:
    """Image de remplacement (SVG encode) portant les initiales du libelle."""
    mots = str(libelle or "NS").split()
    initiales = "".join(mot[0] for mot in mots)[:3].upper() or "NS"
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="300" viewBox="0 0 400 300">'
        '<rect width="400" height="300" fill="#E4E9EF"/>'
        '<text x="50%" y="50%" dominant-baseline="middle" text-anchor="middle" '
        'font-family="system-ui, sans-serif" font-size="64" font-weight="700" fill="#8996a6">'
        f"{_echapper_xml(initiales)}"
        "</text></svg>"
    )
    return "data:image/svg+xml;charset=utf-8," + quote(svg, safe="-_.!~*'()")


@dataclass(frozen=True)
class Produit:
    id: Any
    sku: str
    libelle: str
    description: str | None
    grade: str
    prix_ht: float
    taux_tva: float
    stock: float
    actif: bool
    garantie_mois: float
    categorie_id: Any
    image_hash: str | None
    photo: str
    prix_ttc: float
    achetable: bool


def _nombre_ou(valeur: Any, defaut: float) -> float:
    nombre = en_nombre(valeur)
    return defaut if nombre is None else nombre


def normaliser_produit(donnees: dict[str, Any], tva_defaut: float, base_produits: str) -> Produit:
    """Produit pret a l'affichage, a partir du corps JSON de l'API."""
    libelle = donnees.get("libelle")
    prix_ht = _nombre_ou(donnees.get("prixHt"), 0.0)
    taux = _nombre_ou(donnees.get("tauxTva"), tva_defaut)
    stock = _nombre_ou(donnees.get("stock"), 0.0)
    actif = donnees.get("actif")
    actif = True if actif is None else bool(actif)
    photo = url_photo(donnees.get("imageHash"), base_produits) or image_substitution(libelle)
    return Produit(
        id=donnees.get("id"),
        sku=donnees.get("sku") or "",
        libelle=libelle or "",
        description=donnees.get("description"),
        grade=donnees.get("grade") or "",
        prix_ht=prix_ht,
        taux_tva=taux,
        stock=stock,
        actif=actif,
        garantie_mois=_nombre_ou(donnees.get("garantieMois"), 12.0),
        categorie_id=donnees.get("categorieId"),
        image_hash=donnees.get("imageHash"),
        photo=photo,
        prix_ttc=ttc_depuis_ht(prix_ht, taux, tva_defaut),
        achetable=actif and stock > 0,
    )


def numeros_pages(page: int, total_pages: int) -> list[int | None]:
    """Numeros de pages a afficher (1 a N) ; None marque un trou."""
    courant = page + 1
    numeros: list[int | None] = []
    for numero in range(1, total_pages + 1):
        if numero in (1, total_pages) or courant - 1 <= numero <= courant + 1:
            numeros.append(numero)
        elif numeros[-1] is not None:
            numeros.append(None)
    return numeros


def slugify(texte: str) -> str:
    """Identifiant d'URL : minuscules, sans accents, tirets entre les mots."""
    decompose = unicodedata.normalize("NFD", str(texte).lower())
    sans_accents = "".join(c for c in decompose if not "\u0300" <= c <= "\u036f")
    slug = ""
    for caractere in sans_accents:
        slug += caractere if caractere in "abcdefghijklmnopqrstuvwxyz0123456789" else "-"
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug.strip("-")


def nombre(texte: str) -> float | None:
    """Comme Number() : chaine vide = 0, texte non numerique = None."""
    texte = texte.strip()
    if texte == "":
        return 0.0
    return en_nombre(texte)


def valeur_json(valeur: float | None) -> float | int | None:
    """Nombre tel qu'envoye en JSON : un entier sans point (549 et non 549.0)."""
    if valeur is not None and math.isfinite(valeur) and valeur == int(valeur):
        return int(valeur)
    return valeur if valeur is not None and math.isfinite(valeur) else None


def chaine_nombre(valeur: Any) -> str:
    """Nombre en texte comme le fait JavaScript (549.0 donne 549, 0.2 reste 0.2)."""
    nombre_lu = en_nombre(valeur)
    if nombre_lu is None:
        return ""
    entier = valeur_json(nombre_lu)
    return str(entier)
