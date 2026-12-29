"""Back-office du gestionnaire."""

from datetime import datetime
from typing import Annotated, Any
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form
from pydantic import BaseModel
from starlette.responses import Response

from boutique import formats
from boutique.api_client import ErreurApi
from boutique.contexte import Contexte, contexte_session
from boutique.pages import charger_categories, entier_ou_texte, lignes_de_page

routeur = APIRouter(include_in_schema=False)

Admin = Annotated[Contexte, Depends(contexte_session)]

STATUTS = ["VALIDEE", "PAYEE", "PREPAREE", "EXPEDIEE", "LIVREE", "ANNULEE"]
STATUTS_ENCAISSES = ["PAYEE", "PREPAREE", "EXPEDIEE", "LIVREE"]
TRANSITIONS = {
    "PANIER": ["VALIDEE", "ANNULEE"],
    "VALIDEE": ["PAYEE", "ANNULEE"],
    "PAYEE": ["PREPAREE", "ANNULEE"],
    "PREPAREE": ["EXPEDIEE", "ANNULEE"],
    "EXPEDIEE": ["LIVREE"],
}


def garde(contexte: Contexte) -> Response | None:
    """Renvoie la reponse de refus si l'utilisateur n'est pas gestionnaire."""
    if not contexte.connecte:
        return contexte.vers_connexion(contexte.request.url.path)
    if not contexte.est_gestionnaire:
        return contexte.page("acces_refuse.html")
    return None


def page_admin(contexte: Contexte, gabarit: str, **donnees: Any) -> Response:
    return garde(contexte) or contexte.page(gabarit, **donnees)


# ---------------------------------------------------------------- tableau de bord


def date_pour_tri(commande: dict[str, Any]) -> float:
    try:
        return datetime.fromisoformat(str(commande.get("dateCreation"))).timestamp()
    except ValueError:
        return 0.0


@routeur.get("/admin")
def tableau_de_bord(contexte: Admin) -> Response:
    refus = garde(contexte)
    if refus:
        return refus
    commandes: list[dict[str, Any]] = []
    erreur = None
    try:
        commandes = lignes_de_page(contexte.api.get("/admin/commandes"))
    except ErreurApi as echec:
        erreur = echec.message
    par_statut = {
        s: sum(1 for c in commandes if str(c.get("statut")).upper() == s) for s in STATUTS
    }
    encaisse = sum(
        float(c.get("montantTtc") or 0)
        for c in commandes
        if str(c.get("statut")).upper() in STATUTS_ENCAISSES
    )
    recentes = sorted(commandes, key=date_pour_tri, reverse=True)[:5]
    return contexte.page(
        "admin_tableau.html",
        total=len(commandes),
        a_preparer=par_statut["PAYEE"] + par_statut["PREPAREE"],
        livrees=par_statut["LIVREE"],
        encaisse=encaisse,
        par_statut=par_statut,
        recentes=recentes,
        erreur=erreur,
    )


# ---------------------------------------------------------------- produits


@routeur.get("/admin/produits")
def liste_produits(contexte: Admin, q: str = "", grade: str = "", actif: str = "") -> Response:
    refus = garde(contexte)
    if refus:
        return refus
    reglages = contexte.reglages
    produits: list[formats.Produit] = []
    erreur = None
    try:
        params = {"page": 0, "taille": reglages.taille_admin}
        donnees = contexte.api.get("/catalogue/produits", params)
        produits = [
            formats.normaliser_produit(p, reglages.tva_defaut, reglages.base_produits)
            for p in lignes_de_page(donnees)
        ]
    except ErreurApi as echec:
        erreur = echec.message
    produits = [p for p in produits if retenir(p, q, grade, actif)]
    return contexte.page(
        "admin_produits.html", produits=produits, erreur=erreur, q=q, grade=grade, actif=actif
    )


def retenir(produit: formats.Produit, q: str, grade: str, actif: str) -> bool:
    """Filtres locaux du back-office : texte (libelle ou SKU), grade, produit actif ou non."""
    if q and q.lower() not in f"{produit.libelle} {produit.sku}".lower():
        return False
    if grade and produit.grade != grade:
        return False
    if actif == "oui" and not produit.actif:
        return False
    return not (actif == "non" and produit.actif)


@routeur.post("/admin/produits/{identifiant}/supprimer")
def supprimer_produit(identifiant: str, contexte: Admin) -> Response:
    refus = garde(contexte)
    if refus:
        return refus
    try:
        contexte.api.delete("/admin/produits/" + quote(identifiant, safe=""))
    except ErreurApi as echec:
        return contexte.rediriger("/admin/produits", erreur=echec.message)
    return contexte.rediriger("/admin/produits", succes="Produit supprime.")


class FormulaireProduit(BaseModel):
    sku: str = ""
    libelle: str = ""
    description: str = ""
    categorie: str = ""
    grade: str = "A"
    prixHt: str = ""
    tauxTva: str = ""
    stock: str = ""
    garantieMois: str = ""
    actif: str | None = None


FORMULAIRE_VIDE = FormulaireProduit(tauxTva="0.20", stock="0", garantieMois="12", actif="on")


def valider_produit(formulaire: FormulaireProduit) -> dict[str, str]:
    """Erreurs de saisie par champ, dans l'ordre d'affichage."""
    erreurs: dict[str, str] = {}
    if not formulaire.sku.strip():
        erreurs["sku"] = "Le SKU est obligatoire."
    if not formulaire.libelle.strip():
        erreurs["libelle"] = "Le libelle est obligatoire."
    if formulaire.grade not in ("A", "B", "C"):
        erreurs["grade"] = "Grade obligatoire (A, B ou C)."
    prix = formats.nombre(formulaire.prixHt)
    if formulaire.prixHt == "" or (prix is not None and prix < 0):
        erreurs["prixHt"] = "Prix HT invalide."
    stock = formats.nombre(formulaire.stock)
    if stock is not None and stock < 0:
        erreurs["stock"] = "Stock invalide."
    return erreurs


def corps_produit(formulaire: FormulaireProduit) -> dict[str, Any]:
    """Corps JSON envoye a l'API pour creer ou modifier un produit."""
    categorie = formats.nombre(formulaire.categorie) if formulaire.categorie else None
    return {
        "sku": formulaire.sku.strip(),
        "libelle": formulaire.libelle.strip(),
        "description": formulaire.description,
        "grade": formulaire.grade,
        "prixHt": formats.valeur_json(formats.nombre(formulaire.prixHt)),
        "tauxTva": formats.valeur_json(formats.nombre(formulaire.tauxTva)),
        "stock": formats.valeur_json(formats.nombre(formulaire.stock)),
        "garantieMois": formats.valeur_json(formats.nombre(formulaire.garantieMois)),
        "categorieId": formats.valeur_json(categorie),
        "actif": formulaire.actif is not None,
    }


def formulaire_depuis_produit(donnees: dict[str, Any], tva_defaut: float) -> FormulaireProduit:
    p = formats.normaliser_produit(donnees, tva_defaut, "")
    categorie = p.categorie_id
    return FormulaireProduit(
        sku=p.sku,
        libelle=p.libelle,
        description=p.description or "",
        grade=p.grade or "A",
        prixHt=formats.chaine_nombre(p.prix_ht),
        tauxTva=formats.chaine_nombre(p.taux_tva),
        stock=formats.chaine_nombre(p.stock),
        garantieMois=formats.chaine_nombre(p.garantie_mois),
        categorie="" if categorie is None else str(categorie),
        actif="on" if p.actif else None,
    )


def page_formulaire(
    contexte: Contexte,
    formulaire: FormulaireProduit,
    identifiant: str | None,
    erreur: str | None = None,
    erreurs: dict[str, str] | None = None,
) -> Response:
    return contexte.page(
        "admin_produit_form.html",
        form=formulaire,
        identifiant=identifiant,
        erreur=erreur,
        erreurs=erreurs or {},
        categories=charger_categories(contexte.api),
    )


@routeur.get("/admin/produits/nouveau")
def nouveau_produit(contexte: Admin) -> Response:
    return garde(contexte) or page_formulaire(contexte, FORMULAIRE_VIDE, None)


@routeur.post("/admin/produits/nouveau")
def creer_produit(contexte: Admin, formulaire: Annotated[FormulaireProduit, Form()]) -> Response:
    return enregistrer(contexte, formulaire, None)


@routeur.get("/admin/produits/{identifiant}")
def editer_produit(identifiant: str, contexte: Admin) -> Response:
    refus = garde(contexte)
    if refus:
        return refus
    try:
        donnees = contexte.api.get("/catalogue/produits/" + quote(identifiant, safe=""))
    except ErreurApi as echec:
        return page_formulaire(contexte, FORMULAIRE_VIDE, identifiant, erreur=echec.message)
    formulaire = formulaire_depuis_produit(donnees, contexte.reglages.tva_defaut)
    return page_formulaire(contexte, formulaire, identifiant)


@routeur.post("/admin/produits/{identifiant}")
def modifier_produit(
    identifiant: str, contexte: Admin, formulaire: Annotated[FormulaireProduit, Form()]
) -> Response:
    return enregistrer(contexte, formulaire, identifiant)


def enregistrer(
    contexte: Contexte, formulaire: FormulaireProduit, identifiant: str | None
) -> Response:
    refus = garde(contexte)
    if refus:
        return refus
    erreurs = valider_produit(formulaire)
    if erreurs:
        return page_formulaire(contexte, formulaire, identifiant, erreurs=erreurs)
    corps = corps_produit(formulaire)
    try:
        if identifiant is None:
            contexte.api.post("/admin/produits", corps)
        else:
            contexte.api.put("/admin/produits/" + quote(identifiant, safe=""), corps)
    except ErreurApi as echec:
        texte = "Conflit : ce SKU existe deja." if echec.statut == 409 else echec.message
        return page_formulaire(contexte, formulaire, identifiant, erreur=texte)
    return contexte.rediriger("/admin/produits")


# ---------------------------------------------------------------- commandes


@routeur.get("/admin/commandes")
def liste_commandes(contexte: Admin, statut: str = "") -> Response:
    refus = garde(contexte)
    if refus:
        return refus
    commandes: list[dict[str, Any]] = []
    erreur = None
    try:
        params = {"statut": statut} if statut else None
        commandes = lignes_de_page(contexte.api.get("/admin/commandes", params))
    except ErreurApi as echec:
        erreur = echec.message
    return contexte.page(
        "admin_commandes.html",
        commandes=commandes,
        erreur=erreur,
        statut=statut,
        statuts=STATUTS,
        transitions=TRANSITIONS,
    )


@routeur.post("/admin/commandes/{reference}/statut")
def changer_statut(
    reference: str,
    contexte: Admin,
    statut: Annotated[str, Form()] = "",
    filtre: Annotated[str, Form()] = "",
) -> Response:
    refus = garde(contexte)
    if refus:
        return refus
    retour = "/admin/commandes" + ("?statut=" + quote(filtre, safe="") if filtre else "")
    try:
        chemin = "/admin/commandes/" + quote(reference, safe="") + "/statut"
        contexte.api.put(chemin, {"statut": statut})
    except ErreurApi as echec:
        texte = (
            "Transition non autorisee pour cette commande."
            if echec.statut == 409
            else echec.message
        )
        return contexte.rediriger(retour, erreur=texte)
    libelle = formats.decrire_statut(statut)[1]
    return contexte.rediriger(retour, succes=f"Commande {reference} : {libelle}.")


# ---------------------------------------------------------------- categories


def page_categories(
    contexte: Contexte,
    erreur: str | None = None,
    libelle: str = "",
    slug: str = "",
    parent: str = "",
) -> Response:
    categories = charger_categories(contexte.api)
    noms = {c.get("id"): c.get("libelle") for c in categories}
    return contexte.page(
        "admin_categories.html",
        categories=categories,
        noms=noms,
        erreur=erreur,
        libelle=libelle,
        slug=slug,
        parent=parent,
    )


@routeur.get("/admin/categories")
def liste_categories(contexte: Admin) -> Response:
    return garde(contexte) or page_categories(contexte)


@routeur.post("/admin/categories")
def creer_categorie(
    contexte: Admin,
    libelle: Annotated[str, Form(alias="libelle")] = "",
    slug: Annotated[str, Form()] = "",
    parent: Annotated[str, Form()] = "",
) -> Response:
    refus = garde(contexte)
    if refus:
        return refus
    if not libelle.strip() or not slug.strip():
        texte = "Le libelle et le slug sont obligatoires."
        return page_categories(contexte, texte, libelle, slug, parent)
    corps = {
        "libelle": libelle.strip(),
        "slug": slug.strip(),
        "parentId": entier_ou_texte(parent) if parent else None,
    }
    try:
        contexte.api.post("/admin/categories", corps)
    except ErreurApi as echec:
        texte = "Ce slug existe deja." if echec.statut == 409 else echec.message
        return page_categories(contexte, texte, libelle, slug, parent)
    return contexte.rediriger("/admin/categories", succes="Categorie creee.")


@routeur.get("/admin/{reste:path}")
def route_inconnue(reste: str, contexte: Admin) -> Response:
    return contexte.rediriger("/admin")
