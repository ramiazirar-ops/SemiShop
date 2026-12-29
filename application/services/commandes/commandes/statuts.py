"""Statuts d'une commande et transitions autorisees."""

from semishop_commun.erreurs import regle_metier

from commandes.validation import rogner

PANIER = "PANIER"
VALIDEE = "VALIDEE"
PAYEE = "PAYEE"
PREPAREE = "PREPAREE"
EXPEDIEE = "EXPEDIEE"
LIVREE = "LIVREE"
ANNULEE = "ANNULEE"

TOUS_LES_STATUTS = (PANIER, VALIDEE, PAYEE, PREPAREE, EXPEDIEE, LIVREE, ANNULEE)

TRANSITIONS: dict[str, tuple[str, ...]] = {
    PANIER: (VALIDEE, ANNULEE),
    VALIDEE: (PAYEE, ANNULEE),
    PAYEE: (PREPAREE, ANNULEE),
    PREPAREE: (EXPEDIEE, ANNULEE),
    EXPEDIEE: (LIVREE,),
    LIVREE: (),
    ANNULEE: (),
}

STATUTS_STOCK_RETIRE = (VALIDEE, PAYEE, PREPAREE, EXPEDIEE, LIVREE)


def peut_passer_a(courant: str, cible: str) -> bool:
    """Vrai si la transition de `courant` vers `cible` est autorisee."""
    return cible in TRANSITIONS[courant]


def stock_retire(statut: str) -> bool:
    """Vrai si, dans ce statut, le stock des lignes a deja ete retire."""
    return statut in STATUTS_STOCK_RETIRE


def lire_statut(valeur: str) -> str:
    """Convertit un texte en statut connu, ou leve l'erreur STATUT_INCONNU."""
    statut = rogner(valeur).upper()
    if statut not in TOUS_LES_STATUTS:
        raise regle_metier("STATUT_INCONNU", "Statut inconnu : " + valeur + ".")
    return statut
