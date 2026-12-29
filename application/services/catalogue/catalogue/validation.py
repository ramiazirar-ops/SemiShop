"""Lecture des corps JSON, conversion des parametres et controle des champs."""

import re
from decimal import Decimal
from typing import Any

from semishop_commun.erreurs import Detail, ErreurMetier, requete_invalide
from semishop_commun.json_io import lire_json

from catalogue.schemas import CategorieSaisie, DonneesCategorie, DonneesProduit, ProduitSaisi

MESSAGE_VALIDATION = "Une ou plusieurs valeurs sont invalides."
MESSAGE_CORPS_ILLISIBLE = "Le corps de la requete est absent ou mal forme."
MESSAGE_TYPE_INVALIDE = "Parametre de type invalide."
RAISON_TYPE_INVALIDE = "type attendu incorrect pour la valeur fournie"

GRADES = ("A", "B", "C")

ENTIER_MIN = -(2**31)
ENTIER_MAX = 2**31 - 1
LONG_MIN = -(2**63)
LONG_MAX = 2**63 - 1

_FORME_ENTIER = re.compile(r"[+-]?[0-9]+")
_FORME_DECIMAL = re.compile(r"[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?")


# ---------------------------------------------------------------------------
# Outils de texte
# ---------------------------------------------------------------------------


def rogner(texte: str) -> str:
    """Retire les caracteres de controle et les espaces en debut et fin de texte."""
    debut = 0
    fin = len(texte)
    while debut < fin and texte[debut] <= " ":
        debut += 1
    while fin > debut and texte[fin - 1] <= " ":
        fin -= 1
    return texte[debut:fin]


def est_vide(texte: str | None) -> bool:
    """Vrai si le texte est absent ou ne contient que des espaces."""
    return texte is None or rogner(texte) == ""


def est_blanc(texte: str) -> bool:
    """Vrai si le texte est vide ou ne contient que des blancs."""
    return texte.strip() == ""


# ---------------------------------------------------------------------------
# Erreurs de lecture
# ---------------------------------------------------------------------------


def corps_illisible() -> ErreurMetier:
    return requete_invalide("CORPS_ILLISIBLE", MESSAGE_CORPS_ILLISIBLE)


def type_invalide(nom: str) -> ErreurMetier:
    detail = Detail(nom, RAISON_TYPE_INVALIDE)
    return requete_invalide("VALIDATION", MESSAGE_TYPE_INVALIDE, [detail])


def texte_requis(valeur: str | None) -> str:
    """Texte qui ne peut pas etre absent apres les controles."""
    if valeur is None:
        raise RuntimeError("Texte obligatoire absent apres controle")
    return valeur


def entier_requis(valeur: int | None) -> int:
    """Entier qui ne peut pas etre absent apres les controles."""
    if valeur is None:
        raise RuntimeError("Entier obligatoire absent apres controle")
    return valeur


def decimal_requis(valeur: Decimal | None) -> Decimal:
    """Decimal qui ne peut pas etre absent apres les controles."""
    if valeur is None:
        raise RuntimeError("Decimal obligatoire absent apres controle")
    return valeur


# ---------------------------------------------------------------------------
# Parametres de chemin et de requete
# ---------------------------------------------------------------------------


def lire_entier_borne(nom: str, texte: str, minimum: int, maximum: int) -> int:
    """Convertit un parametre en entier ; une valeur illisible est une erreur de type."""
    propre = "".join(texte.split())
    if _FORME_ENTIER.fullmatch(propre) is None:
        raise type_invalide(nom)
    valeur = int(propre)
    if valeur < minimum or valeur > maximum:
        raise type_invalide(nom)
    return valeur


def lire_identifiant(nom: str, texte: str) -> int:
    """Identifiant de chemin (entier sur 64 bits)."""
    return lire_entier_borne(nom, texte, LONG_MIN, LONG_MAX)


def lire_entier_optionnel(nom: str, texte: str | None) -> int | None:
    """Parametre de requete entier facultatif ; absent ou vide donne `None`."""
    if texte is None or texte == "":
        return None
    return lire_entier_borne(nom, texte, ENTIER_MIN, ENTIER_MAX)


# ---------------------------------------------------------------------------
# Lecture du corps JSON
# ---------------------------------------------------------------------------


def lire_objet_json(octets: bytes) -> dict[str, Any]:
    """Decode le corps de la requete ; il doit s'agir d'un objet JSON."""
    try:
        valeur = lire_json(octets)
    except (ValueError, RecursionError):
        raise corps_illisible() from None
    if not isinstance(valeur, dict):
        raise corps_illisible()
    return valeur


def lire_texte(valeur: Any) -> str | None:
    """Texte : une chaine, ou un nombre ou un booleen converti en texte."""
    if valeur is None or isinstance(valeur, str):
        return valeur
    if isinstance(valeur, bool):
        return "true" if valeur else "false"
    if isinstance(valeur, int | Decimal):
        return str(valeur)
    raise corps_illisible()


def lire_entier(valeur: Any, minimum: int = ENTIER_MIN, maximum: int = ENTIER_MAX) -> int | None:
    """Entier : un nombre (partie decimale tronquee) ou un texte qui en contient un."""
    if valeur is None:
        return None
    if isinstance(valeur, bool):
        raise corps_illisible()
    if isinstance(valeur, Decimal):
        if valeur.adjusted() > 25:
            raise corps_illisible()
        resultat = int(valeur)
    elif isinstance(valeur, int):
        resultat = valeur
    elif isinstance(valeur, str):
        propre = valeur.strip()
        if propre == "":
            return None
        if _FORME_ENTIER.fullmatch(propre) is None:
            raise corps_illisible()
        resultat = int(propre)
    else:
        raise corps_illisible()
    if resultat < minimum or resultat > maximum:
        raise corps_illisible()
    return resultat


def lire_long(valeur: Any) -> int | None:
    return lire_entier(valeur, LONG_MIN, LONG_MAX)


def lire_decimal(valeur: Any) -> Decimal | None:
    """Decimal : un nombre, ou un texte qui en contient un."""
    if valeur is None:
        return None
    if isinstance(valeur, bool):
        raise corps_illisible()
    if isinstance(valeur, Decimal):
        return valeur
    if isinstance(valeur, int):
        return Decimal(valeur)
    if isinstance(valeur, str):
        propre = valeur.strip()
        if propre == "":
            return None
        if _FORME_DECIMAL.fullmatch(propre) is None:
            raise corps_illisible()
        return Decimal(propre)
    raise corps_illisible()


def lire_booleen(valeur: Any) -> bool | None:
    """Booleen : `true` ou `false`, nus ou entre guillemets."""
    if valeur is None or isinstance(valeur, bool):
        return valeur
    if isinstance(valeur, str):
        propre = valeur.strip()
        if propre == "":
            return None
        if propre in ("true", "True"):
            return True
        if propre in ("false", "False"):
            return False
    raise corps_illisible()


# ---------------------------------------------------------------------------
# Produit
# ---------------------------------------------------------------------------


def lire_produit(octets: bytes) -> ProduitSaisi:
    """Lit le corps JSON d'un produit ; rien n'est controle a ce stade."""
    corps = lire_objet_json(octets)
    return ProduitSaisi(
        sku=lire_texte(corps.get("sku")),
        libelle=lire_texte(corps.get("libelle")),
        description=lire_texte(corps.get("description")),
        categorie_id=lire_long(corps.get("categorieId")),
        grade=lire_texte(corps.get("grade")),
        prix_ht=lire_decimal(corps.get("prixHt")),
        taux_tva=lire_decimal(corps.get("tauxTva")),
        stock=lire_entier(corps.get("stock")),
        actif=lire_booleen(corps.get("actif")),
        garantie_mois=lire_entier(corps.get("garantieMois")),
        image_hash=lire_texte(corps.get("imageHash")),
    )


def controler_produit(saisi: ProduitSaisi) -> list[Detail]:
    """Un detail par champ en echec, dans l'ordre de declaration des champs."""
    details: list[Detail] = []
    if est_vide(saisi.sku):
        details.append(Detail("sku", "Le sku est obligatoire."))
    elif len(texte_requis(saisi.sku)) > 40:
        details.append(Detail("sku", "Le sku ne doit pas depasser 40 caracteres."))
    if est_vide(saisi.libelle):
        details.append(Detail("libelle", "Le libelle est obligatoire."))
    elif len(texte_requis(saisi.libelle)) > 200:
        details.append(Detail("libelle", "Le libelle ne doit pas depasser 200 caracteres."))
    if saisi.categorie_id is None:
        details.append(Detail("categorieId", "La categorie est obligatoire."))
    if saisi.grade is None:
        details.append(Detail("grade", "Le grade est obligatoire."))
    elif saisi.grade not in GRADES:
        details.append(Detail("grade", "Le grade doit valoir A, B ou C."))
    if saisi.prix_ht is None:
        details.append(Detail("prixHt", "Le prix HT est obligatoire."))
    elif saisi.prix_ht < 0:
        details.append(Detail("prixHt", "Le prix HT doit etre positif ou nul."))
    if saisi.taux_tva is not None and saisi.taux_tva < 0:
        details.append(Detail("tauxTva", "Le taux de TVA doit etre positif ou nul."))
    if saisi.stock is not None and saisi.stock < 0:
        details.append(Detail("stock", "Le stock doit etre positif ou nul."))
    if saisi.garantie_mois is not None and saisi.garantie_mois < 0:
        details.append(Detail("garantieMois", "La garantie doit etre positive ou nulle."))
    if saisi.image_hash is not None and len(saisi.image_hash) > 64:
        details.append(
            Detail(
                "imageHash",
                "Le hash d'image (adressage par contenu) ne doit pas depasser 64 caracteres.",
            )
        )
    return details


def valider_produit(octets: bytes) -> DonneesProduit:
    """Lit puis controle le corps d'un produit."""
    saisi = lire_produit(octets)
    details = controler_produit(saisi)
    if details:
        raise requete_invalide("VALIDATION", MESSAGE_VALIDATION, details)
    return DonneesProduit(
        sku=texte_requis(saisi.sku),
        libelle=texte_requis(saisi.libelle),
        description=saisi.description,
        categorie_id=entier_requis(saisi.categorie_id),
        grade=texte_requis(saisi.grade),
        prix_ht=decimal_requis(saisi.prix_ht),
        taux_tva=saisi.taux_tva,
        stock=saisi.stock,
        actif=saisi.actif,
        garantie_mois=saisi.garantie_mois,
        image_hash=saisi.image_hash,
    )


# ---------------------------------------------------------------------------
# Categorie
# ---------------------------------------------------------------------------


def lire_categorie(octets: bytes) -> CategorieSaisie:
    corps = lire_objet_json(octets)
    return CategorieSaisie(
        libelle=lire_texte(corps.get("libelle")),
        slug=lire_texte(corps.get("slug")),
        parent_id=lire_long(corps.get("parentId")),
    )


def controler_categorie(saisie: CategorieSaisie) -> list[Detail]:
    details: list[Detail] = []
    if est_vide(saisie.libelle):
        details.append(Detail("libelle", "Le libelle est obligatoire."))
    elif len(texte_requis(saisie.libelle)) > 120:
        details.append(Detail("libelle", "Le libelle ne doit pas depasser 120 caracteres."))
    if est_vide(saisie.slug):
        details.append(Detail("slug", "Le slug est obligatoire."))
    elif len(texte_requis(saisie.slug)) > 140:
        details.append(Detail("slug", "Le slug ne doit pas depasser 140 caracteres."))
    return details


def valider_categorie(octets: bytes) -> DonneesCategorie:
    saisie = lire_categorie(octets)
    details = controler_categorie(saisie)
    if details:
        raise requete_invalide("VALIDATION", MESSAGE_VALIDATION, details)
    return DonneesCategorie(
        libelle=texte_requis(saisie.libelle),
        slug=texte_requis(saisie.slug),
        parent_id=saisie.parent_id,
    )


# ---------------------------------------------------------------------------
# Retrait de stock
# ---------------------------------------------------------------------------


def valider_quantite(octets: bytes) -> int:
    """Lit le corps `{"quantite": n}` ; la quantite est obligatoire."""
    corps = lire_objet_json(octets)
    quantite = lire_entier(corps.get("quantite"))
    if quantite is None:
        detail = Detail("quantite", "La quantite est obligatoire.")
        raise requete_invalide("VALIDATION", MESSAGE_VALIDATION, [detail])
    return quantite
