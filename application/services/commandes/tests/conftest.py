from datetime import UTC, datetime
from decimal import Decimal

import pytest

from commandes.service_commandes import ServiceCommandes
from tests.doubles import ClientsEnMemoire, CommandesEnMemoire, PaiementsEnMemoire
from tests.faux_catalogue import FauxCatalogue

TAUX = Decimal("0.200")
MAINTENANT = datetime(2026, 12, 4, 10, 15, 30, 120000, tzinfo=UTC)


class Contexte:
    """Un service branche sur des depots en memoire et un faux catalogue."""

    def __init__(self) -> None:
        self.commandes = CommandesEnMemoire()
        self.paiements = PaiementsEnMemoire()
        self.catalogue = FauxCatalogue()
        self.service = ServiceCommandes(
            self.commandes,
            ClientsEnMemoire(),
            self.paiements,
            self.catalogue,
            TAUX,
            horloge=lambda: MAINTENANT,
        )


@pytest.fixture
def contexte() -> Contexte:
    return Contexte()
