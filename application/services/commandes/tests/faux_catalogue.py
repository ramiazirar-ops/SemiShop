"""Faux catalogue : deux doubles qui suivent le contrat HTTP du vrai service.

- `FauxCatalogue` remplace `ClientCatalogue` dans les tests du service metier ;
- `fabriquer_transport` simule le serveur HTTP, pour tester `ClientCatalogue` lui-meme.
"""

import json
from dataclasses import dataclass
from decimal import Decimal

import httpx
from semishop_commun.erreurs import ErreurMetier

from commandes.client_catalogue import (
    StockInsuffisant,
    catalogue_injoignable,
    produit_introuvable,
)
from commandes.modeles import Disponibilite


@dataclass
class ProduitFaux:
    id: int
    libelle: str
    prix_ht: Decimal
    stock: int
    actif: bool = True
    taux_tva: Decimal = Decimal("0.200")


def produits_standard() -> dict[int, ProduitFaux]:
    return {
        1: ProduitFaux(1, "Portable 14 pouces", Decimal("549.00"), 5),
        2: ProduitFaux(2, "Souris sans fil", Decimal("10.02"), 20),
        3: ProduitFaux(3, "Ecran 24 pouces", Decimal("1.13"), 3),
        4: ProduitFaux(4, "Telephone reconditionne", Decimal("100.00"), 0),
        5: ProduitFaux(5, "Clavier retire de la vente", Decimal("30.00"), 4, actif=False),
    }


class FauxCatalogue:
    """Catalogue en memoire : meme comportement que le service, sans reseau."""

    def __init__(self, produits: dict[int, ProduitFaux] | None = None) -> None:
        self.produits = produits if produits is not None else produits_standard()
        self.appels: list[tuple[str, int, int]] = []
        self.panne: ErreurMetier | None = None

    def tomber_en_panne(self) -> None:
        self.panne = catalogue_injoignable()

    def trouver(self, produit_id: int) -> ProduitFaux:
        if self.panne is not None:
            raise self.panne
        if produit_id not in self.produits:
            raise produit_introuvable(produit_id)
        return self.produits[produit_id]

    def stock(self, produit_id: int) -> int:
        return self.produits[produit_id].stock

    def disponibilite(self, produit_id: int) -> Disponibilite:
        produit = self.trouver(produit_id)
        return Disponibilite(
            produit.id,
            produit.libelle,
            produit.prix_ht,
            produit.taux_tva,
            produit.stock,
            produit.actif,
        )

    def decrementer_stock(self, produit_id: int, quantite: int) -> None:
        self.appels.append(("decrement", produit_id, quantite))
        produit = self.trouver(produit_id)
        if quantite > 0 and produit.stock < quantite:
            raise StockInsuffisant(produit_id)
        produit.stock -= quantite

    def remettre_stock(self, produit_id: int, quantite: int) -> None:
        self.decrementer_stock(produit_id, -quantite)


def fabriquer_transport(
    produits: dict[int, ProduitFaux] | None = None, statut_force: int | None = None
) -> httpx.MockTransport:
    """Transport httpx qui joue le role du service catalogue (routes disponibilite et decrement)."""
    base = produits if produits is not None else produits_standard()

    def repondre(requete: httpx.Request) -> httpx.Response:
        if statut_force is not None:
            return httpx.Response(statut_force, text="erreur")
        morceaux = requete.url.path.strip("/").split("/")
        produit = base.get(int(morceaux[1]))
        if produit is None:
            return httpx.Response(404, json={"code": "PRODUIT_INTROUVABLE"})
        if morceaux[2] == "decrement-stock":
            quantite = json.loads(requete.content)["quantite"]
            if quantite == 0:
                return httpx.Response(400, json={"code": "VALIDATION"})
            if quantite > 0 and produit.stock < quantite:
                return httpx.Response(409, json={"code": "STOCK_INSUFFISANT"})
            produit.stock -= quantite
        actif = "true" if produit.actif else "false"
        corps = (
            f'{{"id":{produit.id},"libelle":"{produit.libelle}","stock":{produit.stock},'
            f'"prixHt":{produit.prix_ht},"tauxTva":{produit.taux_tva},"actif":{actif}}}'
        )
        return httpx.Response(200, content=corps, headers={"Content-Type": "application/json"})

    return httpx.MockTransport(repondre)
