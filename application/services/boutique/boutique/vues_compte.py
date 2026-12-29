"""Pages du client connecte : tunnel de commande, liste et detail des commandes."""

from typing import Annotated, Any
from urllib.parse import quote

from fastapi import APIRouter, Depends
from starlette.responses import Response

from boutique import formats
from boutique.api_client import ErreurApi
from boutique.contexte import Contexte, contexte_public
from boutique.vues_public import decrire_lignes

routeur = APIRouter(include_in_schema=False)

Public = Annotated[Contexte, Depends(contexte_public)]

ETAPES = ["Adresse", "Recapitulatif", "Paiement", "Confirmation"]


@routeur.get("/checkout")
def commander(contexte: Public) -> Response:
    if not contexte.connecte:
        return contexte.vers_connexion("/checkout")
    brut = contexte.panier or {}
    panier = {cle: brut.get(cle) or 0 for cle in ("montantHt", "montantTva", "montantTtc")}
    utilisateur = contexte.utilisateur or {}
    donnees = {
        "lignes": contexte.lignes_panier(),
        **panier,
        "prenom": utilisateur.get("prenom"),
        "nom": utilisateur.get("nom"),
        "jeton": None,
    }
    lignes = decrire_lignes(contexte)
    return contexte.page(
        "checkout.html",
        donnees=donnees,
        lignes=lignes,
        nb_articles=int(sum(ligne["quantite"] for ligne in lignes)),
        panier=panier,
        etapes=ETAPES,
    )


@routeur.get("/mes-commandes")
def mes_commandes(contexte: Public) -> Response:
    if not contexte.connecte:
        return contexte.vers_connexion("/mes-commandes")
    commandes: list[dict[str, Any]] = []
    erreur = None
    try:
        commandes = contexte.api.get("/commandes") or []
    except ErreurApi as echec:
        erreur = echec.message
    return contexte.page("mes_commandes.html", commandes=commandes, erreur=erreur)


@routeur.get("/mes-commandes/{reference}")
def detail_commande(reference: str, contexte: Public) -> Response:
    if not contexte.connecte:
        return contexte.vers_connexion("/mes-commandes/" + reference)
    try:
        commande = contexte.api.get("/commandes/" + quote(reference, safe=""))
    except ErreurApi as echec:
        return contexte.page("commande_detail.html", commande=None, erreur=echec.message, lignes=[])
    lignes = []
    for ligne in commande.get("lignes") or []:
        ttc = formats.ttc_depuis_ht(
            ligne.get("prixUnitaireHt"), ligne.get("tauxTva"), contexte.reglages.tva_defaut
        )
        lignes.append({**ligne, "total_ttc": ttc * float(ligne.get("quantite") or 0)})
    return contexte.page("commande_detail.html", commande=commande, erreur=None, lignes=lignes)
