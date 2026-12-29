from collections.abc import Callable
from decimal import Decimal
from typing import Any

import pytest
from semishop_commun.erreurs import ErreurMetier

from commandes import statuts
from tests.conftest import MAINTENANT, Contexte


def erreur_de(fonction: Callable[..., Any], *arguments: Any) -> ErreurMetier:
    with pytest.raises(ErreurMetier) as erreur:
        fonction(*arguments)
    return erreur.value


def test_premier_ajout_cree_le_panier(contexte: Contexte) -> None:
    panier = contexte.service.ajouter_ligne(1, 1, 2)
    assert panier.statut == statuts.PANIER
    assert panier.reference.startswith("NS-")
    assert panier.reference.endswith("-000001")
    assert len(panier.lignes) == 1
    ligne = panier.lignes[0]
    assert (ligne.libelle_produit, ligne.prix_unitaire_ht, ligne.quantite) == (
        "Portable 14 pouces",
        Decimal("549.00"),
        2,
    )
    assert panier.montant_ht == Decimal("1098.00")
    assert panier.montant_tva == Decimal("219.60")
    assert panier.montant_ttc == Decimal("1317.60")
    assert panier.date_maj == MAINTENANT


def test_deuxieme_produit_et_meme_produit(contexte: Contexte) -> None:
    contexte.service.ajouter_ligne(1, 1, 1)
    contexte.service.ajouter_ligne(1, 2, 3)
    panier = contexte.service.ajouter_ligne(1, 1, 1)
    assert [(ligne.produit_id, ligne.quantite) for ligne in panier.lignes] == [(1, 2), (2, 3)]
    assert len(contexte.commandes.commandes) == 1


def test_produit_hors_vente(contexte: Contexte) -> None:
    for produit_id in (4, 5):
        erreur = erreur_de(contexte.service.ajouter_ligne, 1, produit_id, 1)
        assert (erreur.statut, erreur.code) == (422, "PRODUIT_INDISPONIBLE")
        assert erreur.message == f"Produit {produit_id} indisponible a la vente."


def test_produit_inconnu(contexte: Contexte) -> None:
    erreur = erreur_de(contexte.service.ajouter_ligne, 1, 99, 1)
    assert (erreur.statut, erreur.code) == (404, "PRODUIT_INTROUVABLE")


def test_catalogue_en_panne(contexte: Contexte) -> None:
    contexte.catalogue.tomber_en_panne()
    erreur = erreur_de(contexte.service.ajouter_ligne, 1, 1, 1)
    assert (erreur.statut, erreur.code) == (503, "SERVICE_INDISPONIBLE")


def test_client_inconnu(contexte: Contexte) -> None:
    erreur = erreur_de(contexte.service.ajouter_ligne, 42, 1, 1)
    assert (erreur.statut, erreur.code) == (404, "CLIENT_INTROUVABLE")
    assert erreur.message == "Client 42 inconnu."


def test_modifier_la_quantite(contexte: Contexte) -> None:
    panier = contexte.service.ajouter_ligne(1, 2, 1)
    ligne_id = panier.lignes[0].id
    assert ligne_id is not None
    panier = contexte.service.modifier_ligne(1, ligne_id, 4)
    assert panier.lignes[0].quantite == 4
    assert panier.montant_ht == Decimal("40.08")


def test_modifier_sans_panier_ou_ligne_inconnue(contexte: Contexte) -> None:
    erreur = erreur_de(contexte.service.modifier_ligne, 1, 1, 2)
    assert (erreur.statut, erreur.code, erreur.message) == (
        404,
        "PANIER_INTROUVABLE",
        "Aucun panier en cours.",
    )
    contexte.service.ajouter_ligne(1, 2, 1)
    erreur = erreur_de(contexte.service.modifier_ligne, 1, 999, 2)
    assert (erreur.statut, erreur.code) == (404, "LIGNE_INTROUVABLE")
    assert erreur.message == "Ligne 999 absente du panier."


def test_supprimer_une_ligne(contexte: Contexte) -> None:
    panier = contexte.service.ajouter_ligne(1, 1, 1)
    contexte.service.ajouter_ligne(1, 2, 1)
    premiere = panier.lignes[0].id
    assert premiere is not None
    contexte.service.supprimer_ligne(1, premiere)
    restant = contexte.commandes.trouver_panier(1)
    assert restant is not None
    assert [ligne.produit_id for ligne in restant.lignes] == [2]
    assert restant.montant_ht == Decimal("10.02")


def test_validation_du_panier(contexte: Contexte) -> None:
    contexte.service.ajouter_ligne(1, 1, 2)
    contexte.service.ajouter_ligne(1, 2, 1)
    commande = contexte.service.valider_commande(1)
    assert commande.statut == statuts.VALIDEE
    assert contexte.catalogue.stock(1) == 3
    assert contexte.catalogue.stock(2) == 19
    assert contexte.commandes.trouver_panier(1) is None


def test_validation_sans_panier(contexte: Contexte) -> None:
    erreur = erreur_de(contexte.service.valider_commande, 1)
    assert (erreur.statut, erreur.code, erreur.message) == (
        422,
        "PANIER_VIDE",
        "Aucun panier a valider.",
    )


def test_validation_panier_vide(contexte: Contexte) -> None:
    panier = contexte.service.ajouter_ligne(1, 1, 1)
    contexte.service.supprimer_ligne(1, panier.lignes[0].id or 0)
    erreur = erreur_de(contexte.service.valider_commande, 1)
    assert (erreur.code, erreur.message) == ("PANIER_VIDE", "Le panier est vide.")


def test_liste_et_detail_des_commandes(contexte: Contexte) -> None:
    contexte.service.ajouter_ligne(1, 1, 1)
    commande = contexte.service.valider_commande(1)
    assert [c.reference for c in contexte.service.mes_commandes(1)] == [commande.reference]
    assert contexte.service.mes_commandes(2) == []
    assert contexte.service.detail_commande(1, commande.reference) is commande


def test_commande_d_un_autre_client_ou_inconnue(contexte: Contexte) -> None:
    contexte.service.ajouter_ligne(1, 1, 1)
    commande = contexte.service.valider_commande(1)
    autre = erreur_de(contexte.service.detail_commande, 2, commande.reference)
    inconnue = erreur_de(contexte.service.detail_commande, 1, "NS-2026-999999")
    assert (autre.statut, autre.code) == (404, "COMMANDE_INTROUVABLE")
    assert inconnue.message == "Commande NS-2026-999999 introuvable."
    assert autre.message == f"Commande {commande.reference} introuvable."


def test_paiement_par_carte(contexte: Contexte) -> None:
    contexte.service.ajouter_ligne(1, 1, 1)
    commande = contexte.service.valider_commande(1)
    paiement, payee = contexte.service.payer(1, commande.reference, " cb ")
    assert (paiement.moyen, paiement.statut) == ("CB", "ACCEPTE")
    assert paiement.montant_ttc == Decimal("658.80")
    assert payee.statut == statuts.PAYEE
    assert len(contexte.paiements.paiements) == 1


def test_paiement_moyen_inconnu(contexte: Contexte) -> None:
    contexte.service.ajouter_ligne(1, 1, 1)
    commande = contexte.service.valider_commande(1)
    erreur = erreur_de(contexte.service.payer, 1, commande.reference, "cheque")
    assert (erreur.statut, erreur.code) == (422, "MOYEN_INCONNU")
    assert erreur.message == "Moyen de paiement inconnu : attendu CB ou VIREMENT."


def test_paiement_commande_deja_payee(contexte: Contexte) -> None:
    contexte.service.ajouter_ligne(1, 1, 1)
    commande = contexte.service.valider_commande(1)
    contexte.service.payer(1, commande.reference, "VIREMENT")
    erreur = erreur_de(contexte.service.payer, 1, commande.reference, "CB")
    assert (erreur.statut, erreur.code) == (409, "PAIEMENT_IMPOSSIBLE")
    assert erreur.message == f"La commande {commande.reference} n'est pas au statut VALIDEE."


def test_liste_admin_et_filtre(contexte: Contexte) -> None:
    contexte.service.ajouter_ligne(1, 1, 1)
    contexte.service.valider_commande(1)
    contexte.service.ajouter_ligne(2, 2, 1)
    assert len(contexte.service.commandes_admin(None)) == 1
    assert len(contexte.service.commandes_admin(" ")) == 1
    assert len(contexte.service.commandes_admin("validee")) == 1
    assert len(contexte.service.commandes_admin("PAYEE")) == 0
    erreur = erreur_de(contexte.service.commandes_admin, "perdue")
    assert (erreur.statut, erreur.code, erreur.message) == (
        422,
        "STATUT_INCONNU",
        "Statut inconnu : perdue.",
    )


def test_parcours_complet_par_l_administration(contexte: Contexte) -> None:
    contexte.service.ajouter_ligne(1, 1, 1)
    commande = contexte.service.valider_commande(1)
    contexte.service.payer(1, commande.reference, "CB")
    for statut in ("PREPAREE", "EXPEDIEE", "LIVREE"):
        assert contexte.service.changer_statut(commande.reference, statut).statut == statut


def test_transition_interdite(contexte: Contexte) -> None:
    contexte.service.ajouter_ligne(1, 1, 1)
    commande = contexte.service.valider_commande(1)
    erreur = erreur_de(contexte.service.changer_statut, commande.reference, "LIVREE")
    assert (erreur.statut, erreur.code) == (409, "TRANSITION_INVALIDE")
    assert erreur.message == "Transition VALIDEE -> LIVREE interdite (RG-06)."


def test_annulation_remet_le_stock(contexte: Contexte) -> None:
    contexte.service.ajouter_ligne(1, 1, 2)
    commande = contexte.service.valider_commande(1)
    assert contexte.catalogue.stock(1) == 3
    annulee = contexte.service.changer_statut(commande.reference, "ANNULEE")
    assert annulee.statut == statuts.ANNULEE
    assert contexte.catalogue.stock(1) == 5


def test_changement_de_statut_commande_inconnue(contexte: Contexte) -> None:
    erreur = erreur_de(contexte.service.changer_statut, "NS-2026-000404", "PAYEE")
    assert (erreur.statut, erreur.code) == (404, "COMMANDE_INTROUVABLE")
