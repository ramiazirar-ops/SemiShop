"""Regles metier du panier, des commandes, du paiement et de l'administration."""

from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal
from typing import Protocol

from semishop_commun.erreurs import ErreurMetier, conflit, introuvable, regle_metier

from commandes import references, statuts, totaux
from commandes.client_catalogue import StockInsuffisant
from commandes.modeles import Commande, Disponibilite, Ligne, Paiement
from commandes.validation import rogner

MOYENS_DE_PAIEMENT = ("CB", "VIREMENT")
STATUT_PAIEMENT_ACCEPTE = "ACCEPTE"


class AccesCommandes(Protocol):
    def prochain_numero(self) -> int: ...
    def trouver_panier(self, client_id: int) -> Commande | None: ...
    def trouver_par_reference(self, reference: str) -> Commande | None: ...
    def lister_du_client(self, client_id: int) -> list[Commande]: ...
    def lister_hors_panier(self) -> list[Commande]: ...
    def lister_par_statut(self, statut: str) -> list[Commande]: ...
    def creer_panier(self, reference: str, client_id: int, maintenant: datetime) -> Commande: ...
    def enregistrer(self, commande: Commande) -> None: ...


class AccesClients(Protocol):
    def existe(self, client_id: int) -> bool: ...


class AccesPaiements(Protocol):
    def enregistrer(self, paiement: Paiement) -> Paiement: ...


class AccesCatalogue(Protocol):
    def disponibilite(self, produit_id: int) -> Disponibilite: ...
    def decrementer_stock(self, produit_id: int, quantite: int) -> None: ...
    def remettre_stock(self, produit_id: int, quantite: int) -> None: ...


def maintenant_utc() -> datetime:
    return datetime.now(UTC)


class ServiceCommandes:
    """Logique metier du service commandes, sans dependance a HTTP ni a SQL."""

    def __init__(
        self,
        commandes: AccesCommandes,
        clients: AccesClients,
        paiements: AccesPaiements,
        catalogue: AccesCatalogue,
        taux_tva: Decimal,
        horloge: Callable[[], datetime] = maintenant_utc,
    ) -> None:
        self.commandes = commandes
        self.clients = clients
        self.paiements = paiements
        self.catalogue = catalogue
        self.taux_tva = taux_tva
        self.horloge = horloge

    # Panier

    def consulter_panier(self, client_id: int) -> Commande:
        """Panier du client ; sans panier, un panier vide qui n'est pas enregistre."""
        panier = self.commandes.trouver_panier(client_id)
        if panier is not None:
            return panier
        self.exiger_client(client_id)
        return Commande(
            id=None,
            reference="",
            client_id=client_id,
            statut=statuts.PANIER,
            montant_ht=Decimal(0),
            montant_tva=Decimal(0),
            montant_ttc=Decimal(0),
            date_creation=None,
            date_maj=self.horloge(),
        )

    def ajouter_ligne(self, client_id: int, produit_id: int, quantite: int) -> Commande:
        panier = self.commandes.trouver_panier(client_id)
        if panier is None:
            panier = self.creer_panier(client_id)

        disponibilite = self.catalogue.disponibilite(produit_id)
        if not disponibilite.achetable:
            raise regle_metier(
                "PRODUIT_INDISPONIBLE", "Produit " + str(produit_id) + " indisponible a la vente."
            )

        ligne = panier.ligne_par_produit(produit_id)
        if ligne is not None:
            ligne.quantite += quantite
        else:
            panier.lignes.append(
                Ligne(None, produit_id, disponibilite.libelle, disponibilite.prix_ht, quantite)
            )

        self.recalculer(panier)
        self.commandes.enregistrer(panier)
        return panier

    def modifier_ligne(self, client_id: int, ligne_id: int, quantite: int) -> Commande:
        if quantite < 1:
            raise regle_metier(
                "QUANTITE_INVALIDE", "La quantite doit etre superieure ou egale a 1."
            )
        panier = self.exiger_panier(client_id)
        ligne = self.exiger_ligne(panier, ligne_id)
        ligne.quantite = quantite
        self.recalculer(panier)
        self.commandes.enregistrer(panier)
        return panier

    def supprimer_ligne(self, client_id: int, ligne_id: int) -> None:
        panier = self.exiger_panier(client_id)
        ligne = self.exiger_ligne(panier, ligne_id)
        panier.lignes.remove(ligne)
        self.recalculer(panier)
        self.commandes.enregistrer(panier)

    # Commandes

    def valider_commande(self, client_id: int) -> Commande:
        """Passe le panier en commande VALIDEE apres avoir retire le stock de chaque ligne."""
        panier = self.commandes.trouver_panier(client_id)
        if panier is None:
            raise regle_metier("PANIER_VIDE", "Aucun panier a valider.")
        if not panier.lignes:
            raise regle_metier("PANIER_VIDE", "Le panier est vide.")

        retirees: list[Ligne] = []
        try:
            for ligne in panier.lignes:
                self.catalogue.decrementer_stock(ligne.produit_id, ligne.quantite)
                retirees.append(ligne)
        except StockInsuffisant:
            for ligne in retirees:
                self.catalogue.remettre_stock(ligne.produit_id, ligne.quantite)
            raise

        self.changer_statut_de(panier, statuts.VALIDEE)
        self.commandes.enregistrer(panier)
        return panier

    def mes_commandes(self, client_id: int) -> list[Commande]:
        return self.commandes.lister_du_client(client_id)

    def detail_commande(self, client_id: int, reference: str) -> Commande:
        commande = self.exiger_commande(reference)
        if commande.client_id != client_id:
            raise self.commande_introuvable(reference)
        return commande

    def payer(self, client_id: int, reference: str, moyen_brut: str) -> tuple[Paiement, Commande]:
        """Enregistre le paiement d'une commande VALIDEE et la passe a PAYEE."""
        commande = self.detail_commande(client_id, reference)
        if commande.statut != statuts.VALIDEE:
            raise conflit(
                "PAIEMENT_IMPOSSIBLE",
                "La commande " + reference + " n'est pas au statut VALIDEE.",
            )

        moyen = rogner(moyen_brut).upper()
        if moyen not in MOYENS_DE_PAIEMENT:
            raise regle_metier(
                "MOYEN_INCONNU", "Moyen de paiement inconnu : attendu CB ou VIREMENT."
            )

        assert commande.id is not None
        paiement = self.paiements.enregistrer(
            Paiement(None, commande.id, moyen, commande.montant_ttc, STATUT_PAIEMENT_ACCEPTE)
        )
        self.changer_statut_de(commande, statuts.PAYEE)
        self.commandes.enregistrer(commande)
        return paiement, commande

    # Administration

    def commandes_admin(self, statut_brut: str | None) -> list[Commande]:
        if statut_brut is None or statut_brut.strip() == "":
            return self.commandes.lister_hors_panier()
        return self.commandes.lister_par_statut(statuts.lire_statut(statut_brut))

    def changer_statut(self, reference: str, statut_cible_brut: str) -> Commande:
        commande = self.exiger_commande(reference)
        courant = commande.statut
        cible = statuts.lire_statut(statut_cible_brut)

        if not statuts.peut_passer_a(courant, cible):
            raise conflit(
                "TRANSITION_INVALIDE",
                "Transition " + courant + " -> " + cible + " interdite (RG-06).",
            )

        if cible == statuts.ANNULEE and statuts.stock_retire(courant):
            for ligne in commande.lignes:
                self.catalogue.remettre_stock(ligne.produit_id, ligne.quantite)

        self.changer_statut_de(commande, cible)
        self.commandes.enregistrer(commande)
        return commande

    # Outils internes

    def recalculer(self, commande: Commande) -> None:
        montants = totaux.calculer(commande.lignes, self.taux_tva)
        commande.montant_ht = montants.montant_ht
        commande.montant_tva = montants.montant_tva
        commande.montant_ttc = montants.montant_ttc
        commande.date_maj = self.horloge()

    def changer_statut_de(self, commande: Commande, statut: str) -> None:
        commande.statut = statut
        commande.date_maj = self.horloge()

    def creer_panier(self, client_id: int) -> Commande:
        self.exiger_client(client_id)
        reference = references.prochaine_reference(self.commandes)
        return self.commandes.creer_panier(reference, client_id, self.horloge())

    def exiger_client(self, client_id: int) -> None:
        if not self.clients.existe(client_id):
            raise introuvable("CLIENT_INTROUVABLE", "Client " + str(client_id) + " inconnu.")

    def exiger_panier(self, client_id: int) -> Commande:
        panier = self.commandes.trouver_panier(client_id)
        if panier is None:
            raise introuvable("PANIER_INTROUVABLE", "Aucun panier en cours.")
        return panier

    def exiger_ligne(self, panier: Commande, ligne_id: int) -> Ligne:
        ligne = panier.ligne_par_id(ligne_id)
        if ligne is None:
            raise introuvable("LIGNE_INTROUVABLE", "Ligne " + str(ligne_id) + " absente du panier.")
        return ligne

    def exiger_commande(self, reference: str) -> Commande:
        commande = self.commandes.trouver_par_reference(reference)
        if commande is None:
            raise self.commande_introuvable(reference)
        return commande

    def commande_introuvable(self, reference: str) -> ErreurMetier:
        return introuvable("COMMANDE_INTROUVABLE", "Commande " + reference + " introuvable.")
