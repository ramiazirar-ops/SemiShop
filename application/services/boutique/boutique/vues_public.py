"""Pages publiques : accueil, catalogue, fiche produit, panier, connexion."""

from contextlib import suppress
from dataclasses import dataclass
from typing import Annotated, Any
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form
from starlette.responses import Response

from boutique import formats, session
from boutique.api_client import ErreurApi
from boutique.contexte import Contexte, contexte_nu, contexte_public
from boutique.pages import (
    charger_categories,
    chemin_courant,
    entier,
    entier_ou_texte,
    lignes_de_page,
    nombre_de_pages,
)

routeur = APIRouter(include_in_schema=False)

Public = Annotated[Contexte, Depends(contexte_public)]
Nu = Annotated[Contexte, Depends(contexte_nu)]


# ---------------------------------------------------------------- accueil


def lire_produits(contexte: Contexte, params: dict[str, Any]) -> tuple[list[formats.Produit], Any]:
    """Produits d'une page du catalogue, et la reponse brute de l'API."""
    donnees = contexte.api.get("/catalogue/produits", params)
    reglages = contexte.reglages
    produits = [
        formats.normaliser_produit(p, reglages.tva_defaut, reglages.base_produits)
        for p in lignes_de_page(donnees)
    ]
    return produits, donnees


@routeur.get("/")
def accueil(contexte: Public) -> Response:
    produits: list[formats.Produit] = []
    erreur = None
    try:
        params = {"page": 0, "taille": contexte.reglages.taille_selection}
        produits, _ = lire_produits(contexte, params)
    except ErreurApi as echec:
        erreur = echec.message
    return contexte.page("accueil.html", produits=produits, erreur=erreur, retour="/")


# ---------------------------------------------------------------- catalogue


@dataclass
class Filtres:
    q: str = ""
    categorie: str = ""
    grade: str = ""
    prix_min: str = ""
    prix_max: str = ""
    tri: str = ""
    page: int = 0

    def champs_caches(self) -> list[tuple[str, str]]:
        """Filtres non vides, a reporter dans les formulaires de pagination."""
        champs = [
            ("q", self.q),
            ("categorie", self.categorie),
            ("grade", self.grade),
            ("prixMin", self.prix_min),
            ("prixMax", self.prix_max),
            ("tri", self.tri),
        ]
        return [(nom, valeur) for nom, valeur in champs if valeur]


def lire_filtres(parametres: Any) -> Filtres:
    return Filtres(
        q=parametres.get("q", ""),
        categorie=parametres.get("categorie", ""),
        grade=parametres.get("grade", ""),
        prix_min=parametres.get("prixMin", ""),
        prix_max=parametres.get("prixMax", ""),
        tri=parametres.get("tri", ""),
        page=entier(parametres.get("page"), 0),
    )


def borne(texte: str) -> float | None:
    """Borne de prix saisie, ou None si le champ est vide."""
    if not texte:
        return None
    nombre = formats.en_nombre(texte)
    return float("nan") if nombre is None else nombre


def filtrer_par_prix(produits: list[formats.Produit], filtres: Filtres) -> list[formats.Produit]:
    mini = borne(filtres.prix_min)
    maxi = borne(filtres.prix_max)
    if mini is None and maxi is None:
        return produits
    return [
        p
        for p in produits
        if (mini is None or p.prix_ttc >= mini) and (maxi is None or p.prix_ttc <= maxi)
    ]


def trier(produits: list[formats.Produit], tri: str) -> list[formats.Produit]:
    if tri == "prix_asc":
        return sorted(produits, key=lambda p: p.prix_ttc)
    if tri == "prix_desc":
        return sorted(produits, key=lambda p: p.prix_ttc, reverse=True)
    return produits


@routeur.get("/catalogue")
def catalogue(contexte: Public) -> Response:
    filtres = lire_filtres(contexte.request.query_params)
    taille = contexte.reglages.taille_page
    params: dict[str, Any] = {
        "q": filtres.q,
        "categorie": filtres.categorie,
        "grade": filtres.grade,
        "page": filtres.page,
        "taille": taille,
    }
    params = {nom: valeur for nom, valeur in params.items() if valeur != ""}
    produits: list[formats.Produit] = []
    total_pages = 1
    erreur = None
    try:
        produits, donnees = lire_produits(contexte, params)
        total_pages = nombre_de_pages(donnees, taille)
        produits = trier(filtrer_par_prix(produits, filtres), filtres.tri)
    except ErreurApi as echec:
        erreur = echec.message
    return contexte.page(
        "catalogue.html",
        filtres=filtres,
        categories=charger_categories(contexte.api),
        produits=produits,
        erreur=erreur,
        pages=formats.numeros_pages(filtres.page, total_pages),
        page=filtres.page,
        total_pages=total_pages,
        retour=chemin_courant(contexte.request),
    )


# ---------------------------------------------------------------- fiche produit


@routeur.get("/produits/{identifiant}")
def fiche_produit(identifiant: str, contexte: Public) -> Response:
    reglages = contexte.reglages
    erreur = None
    produit = None
    try:
        donnees = contexte.api.get("/catalogue/produits/" + quote(identifiant, safe=""))
        produit = formats.normaliser_produit(donnees, reglages.tva_defaut, reglages.base_produits)
    except ErreurApi as echec:
        erreur = echec.message
    if contexte.message and contexte.message.get("type") == "erreur":
        erreur = str(contexte.message.get("texte"))
    quantite_max = 1
    if produit is not None:
        quantite_max = int(max(1, min(produit.stock or 1, 10)))
    return contexte.page(
        "produit.html",
        produit=produit,
        erreur=erreur,
        quantite_max=quantite_max,
        retour="/produits/" + identifiant,
    )


def adresse_de_connexion(retour: str) -> str:
    """Page de connexion qui ramene a la page d'origine (sans sa requete)."""
    chemin = retour.split("?")[0]
    chemin = "/catalogue" if chemin == "/" else chemin
    return "/connexion?retour=" + quote(chemin, safe="")


def message_ajout(retour: str, libelle: str, quantite: str) -> str | None:
    """Message de succes selon la page d'origine de l'ajout au panier."""
    if retour.startswith("/catalogue"):
        return f"{libelle} a ete ajoute au panier."
    if retour.startswith("/produits/"):
        return f"{quantite} x {libelle} ajoute(s) au panier."
    return None


@routeur.post("/panier/ajouter")
def ajouter_au_panier(
    contexte: Nu,
    produitId: Annotated[str, Form()] = "",
    quantite: Annotated[str, Form()] = "1",
    retour: Annotated[str, Form()] = "/catalogue",
    libelle: Annotated[str, Form()] = "",
) -> Response:
    retour = session.chemin_local(retour) or "/catalogue"
    if contexte.api.jeton is None:
        return contexte.rediriger(adresse_de_connexion(retour))
    corps = {"produitId": entier_ou_texte(produitId), "quantite": entier_ou_texte(quantite)}
    try:
        contexte.api.post("/panier/lignes", corps)
    except ErreurApi as echec:
        return contexte.rediriger(retour, erreur=echec.message)
    return contexte.rediriger(retour, succes=message_ajout(retour, libelle, quantite))


# ---------------------------------------------------------------- panier


def decrire_lignes(contexte: Contexte) -> list[dict[str, Any]]:
    """Lignes du panier avec leur total TTC."""
    lignes = []
    for ligne in contexte.lignes_panier():
        quantite = ligne.get("quantite") or 0
        prix_ht = ligne.get("prixUnitaireHt")
        ttc = formats.ttc_depuis_ht(prix_ht, ligne.get("tauxTva"), contexte.reglages.tva_defaut)
        lignes.append(
            {
                "id": ligne.get("id"),
                "libelle": ligne.get("libelleProduit") or ligne.get("libelle"),
                "grade": ligne.get("grade"),
                "prix_ht": prix_ht,
                "quantite": quantite,
                "total_ttc": ttc * float(quantite),
            }
        )
    return lignes


@routeur.get("/panier")
def panier(contexte: Public) -> Response:
    return contexte.page("panier.html", lignes=decrire_lignes(contexte), panier=contexte.panier)


@routeur.post("/panier/lignes/{ligne_id}/quantite")
def modifier_quantite(
    ligne_id: str, contexte: Nu, quantite: Annotated[str, Form()] = "1"
) -> Response:
    chemin = "/panier/lignes/" + quote(ligne_id, safe="")
    try:
        contexte.api.put(chemin, {"quantite": entier_ou_texte(quantite)})
    except ErreurApi as echec:
        return contexte.rediriger("/panier", erreur=echec.message)
    return contexte.rediriger("/panier")


@routeur.post("/panier/lignes/{ligne_id}/supprimer")
def retirer_ligne(ligne_id: str, contexte: Nu) -> Response:
    try:
        contexte.api.delete("/panier/lignes/" + quote(ligne_id, safe=""))
    except ErreurApi as echec:
        return contexte.rediriger("/panier", erreur=echec.message)
    return contexte.rediriger("/panier")


# ---------------------------------------------------------------- connexion


@routeur.get("/connexion")
def page_connexion(contexte: Public, retour: str = "") -> Response:
    return contexte.page(
        "connexion.html", erreur=None, email="", retour=session.chemin_local(retour) or ""
    )


@routeur.post("/connexion")
def se_connecter(
    contexte: Public,
    email: Annotated[str, Form()] = "",
    password: Annotated[str, Form()] = "",
    retour: Annotated[str, Form()] = "",
) -> Response:
    retour = session.chemin_local(retour) or ""
    try:
        reponse = contexte.api.post("/auth/login", {"email": email, "password": password})
    except ErreurApi as echec:
        texte = "Email ou mot de passe incorrect." if echec.statut == 401 else echec.message
        return contexte.page("connexion.html", erreur=texte, email=email, retour=retour)
    role = reponse.get("role", "")
    destination = retour or ("/admin" if role == "GESTIONNAIRE" else "/mes-commandes")
    sortie = contexte.rediriger(destination)
    session.poser_session(sortie, reponse.get("token", ""), role)
    return sortie


@routeur.post("/deconnexion")
def se_deconnecter(contexte: Nu) -> Response:
    if contexte.api.jeton is not None:
        with suppress(ErreurApi):
            contexte.api.post("/auth/logout")
    contexte.efface_session = True
    return contexte.rediriger("/")
