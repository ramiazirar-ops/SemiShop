"""Appels HTTP vers le service catalogue (disponibilite et stock)."""

from decimal import Decimal
from typing import Any

import httpx
from semishop_commun.erreurs import ErreurMetier, introuvable
from semishop_commun.json_io import lire_json

from commandes.modeles import Disponibilite


class StockInsuffisant(ErreurMetier):
    """Le catalogue a refuse de retirer la quantite demandee (409)."""

    def __init__(self, produit_id: int) -> None:
        super().__init__(
            409, "STOCK_INSUFFISANT", "Stock insuffisant pour le produit " + str(produit_id) + "."
        )


def catalogue_injoignable() -> ErreurMetier:
    return ErreurMetier(503, "SERVICE_INDISPONIBLE", "Le service catalogue est injoignable.")


def produit_introuvable(produit_id: int) -> ErreurMetier:
    return introuvable(
        "PRODUIT_INTROUVABLE", "Produit " + str(produit_id) + " introuvable au catalogue."
    )


class ClientCatalogue:
    """Client du catalogue ; chaque methode traduit les reponses d'erreur en erreurs metier."""

    def __init__(self, client: httpx.Client) -> None:
        self.client = client

    def envoyer(
        self, methode: str, chemin: str, corps: dict[str, Any] | None = None
    ) -> httpx.Response:
        try:
            return self.client.request(
                methode, chemin, json=corps, headers={"Accept": "application/json"}
            )
        except httpx.HTTPError:
            raise catalogue_injoignable() from None

    def disponibilite(self, produit_id: int) -> Disponibilite:
        """Prix courant, stock et etat d'un produit."""
        reponse = self.envoyer("GET", f"/produits/{produit_id}/disponibilite")
        if reponse.status_code == 404:
            raise produit_introuvable(produit_id)
        if not reponse.is_success:
            raise catalogue_injoignable()
        donnees = lire_json(reponse.content)
        return Disponibilite(
            id=donnees["id"],
            libelle=donnees["libelle"],
            prix_ht=Decimal(donnees["prixHt"]),
            taux_tva=Decimal(donnees["tauxTva"]),
            stock=donnees["stock"],
            actif=donnees["actif"],
        )

    def decrementer_stock(self, produit_id: int, quantite: int) -> None:
        """Retire `quantite` unites du stock d'un produit."""
        reponse = self.envoyer(
            "POST", f"/produits/{produit_id}/decrement-stock", {"quantite": quantite}
        )
        if reponse.status_code == 409:
            raise StockInsuffisant(produit_id)
        if reponse.status_code == 404:
            raise produit_introuvable(produit_id)
        if not reponse.is_success:
            raise catalogue_injoignable()

    def remettre_stock(self, produit_id: int, quantite: int) -> None:
        """Remet `quantite` unites en stock (retrait d'une quantite negative)."""
        self.decrementer_stock(produit_id, -quantite)
