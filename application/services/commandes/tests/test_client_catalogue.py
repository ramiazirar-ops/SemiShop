from decimal import Decimal

import httpx
import pytest
from semishop_commun.erreurs import ErreurMetier

from commandes.client_catalogue import ClientCatalogue, StockInsuffisant
from tests.faux_catalogue import ProduitFaux, fabriquer_transport, produits_standard


def creer_client(
    statut_force: int | None = None,
) -> tuple[ClientCatalogue, dict[int, ProduitFaux]]:
    produits = produits_standard()
    http = httpx.Client(
        base_url="http://catalogue:8081", transport=fabriquer_transport(produits, statut_force)
    )
    return ClientCatalogue(http), produits


def test_disponibilite_garde_l_echelle_des_prix() -> None:
    client, _ = creer_client()
    dispo = client.disponibilite(1)
    assert dispo.prix_ht == Decimal("549.00")
    assert str(dispo.prix_ht) == "549.00"
    assert dispo.libelle == "Portable 14 pouces"
    assert dispo.achetable


def test_produit_sans_stock_ou_inactif_non_achetable() -> None:
    client, _ = creer_client()
    assert not client.disponibilite(4).achetable
    assert not client.disponibilite(5).achetable


def test_produit_inconnu() -> None:
    client, _ = creer_client()
    with pytest.raises(ErreurMetier) as erreur:
        client.disponibilite(99)
    assert (erreur.value.statut, erreur.value.code) == (404, "PRODUIT_INTROUVABLE")
    assert erreur.value.message == "Produit 99 introuvable au catalogue."


def test_decrementer_retire_du_stock() -> None:
    client, produits = creer_client()
    client.decrementer_stock(1, 2)
    assert produits[1].stock == 3


def test_remettre_ajoute_au_stock() -> None:
    client, produits = creer_client()
    client.remettre_stock(1, 2)
    assert produits[1].stock == 7


def test_stock_insuffisant() -> None:
    client, _ = creer_client()
    with pytest.raises(StockInsuffisant) as erreur:
        client.decrementer_stock(1, 50)
    assert (erreur.value.statut, erreur.value.code) == (409, "STOCK_INSUFFISANT")
    assert erreur.value.message == "Stock insuffisant pour le produit 1."


@pytest.mark.parametrize("statut", [400, 500, 502])
def test_reponse_inattendue_donne_503(statut: int) -> None:
    client, _ = creer_client(statut)
    for appel in (lambda: client.disponibilite(1), lambda: client.decrementer_stock(1, 1)):
        with pytest.raises(ErreurMetier) as erreur:
            appel()
        assert (erreur.value.statut, erreur.value.code) == (503, "SERVICE_INDISPONIBLE")
        assert erreur.value.message == "Le service catalogue est injoignable."


def test_connexion_refusee_donne_503() -> None:
    def refuser(requete: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refuse")

    client = ClientCatalogue(
        httpx.Client(base_url="http://x", transport=httpx.MockTransport(refuser))
    )
    with pytest.raises(ErreurMetier) as erreur:
        client.disponibilite(1)
    assert (erreur.value.statut, erreur.value.code) == (503, "SERVICE_INDISPONIBLE")
