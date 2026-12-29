from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from catalogue import routes_categories, routes_produits
from catalogue.config import Parametres, lire_parametres
from catalogue.main import creer_application
from catalogue.schemas import Categorie
from catalogue.service_categories import ServiceCategories
from catalogue.service_produits import ServiceProduits
from tests.doubles import DepotCategoriesMemoire, DepotProduitsMemoire, un_produit


@pytest.fixture
def parametres() -> Parametres:
    return lire_parametres()


@pytest.fixture
def categories() -> DepotCategoriesMemoire:
    return DepotCategoriesMemoire(
        [Categorie(1, "Portables", "portables", None), Categorie(2, "Ecrans", "ecrans", None)]
    )


@pytest.fixture
def produits() -> DepotProduitsMemoire:
    return DepotProduitsMemoire(
        [
            un_produit(1, "TST-0001", "Portable alpha", 1, "A", "549.00", 5),
            un_produit(2, "TST-0002", "Portable beta", 1, "B", "399.00", 0),
            un_produit(3, "TST-0003", "Ecran gamma", 2, "C", "129.90", 3, False, None),
        ]
    )


@pytest.fixture
def app(
    produits: DepotProduitsMemoire,
    categories: DepotCategoriesMemoire,
    parametres: Parametres,
) -> FastAPI:
    app = creer_application(avec_base=False)
    app.dependency_overrides[routes_produits.fournir_service] = lambda: ServiceProduits(
        produits, categories, parametres
    )
    app.dependency_overrides[routes_categories.fournir_service] = lambda: ServiceCategories(
        categories
    )
    return app


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
