import pytest
from fastapi.testclient import TestClient

from boutique.config import lire_reglages
from boutique.main import creer_application
from tests.fausse_passerelle import EtatFaux, creer_fausse_passerelle


@pytest.fixture()
def etat() -> EtatFaux:
    return EtatFaux()


@pytest.fixture()
def navigateur(etat: EtatFaux) -> TestClient:
    """Boutique branchee sur la fausse passerelle ; garde les cookies comme un navigateur."""
    api = TestClient(creer_fausse_passerelle(etat), base_url="http://passerelle/api")
    app = creer_application(lire_reglages(), http=api)
    return TestClient(app, follow_redirects=False)


def se_connecter(navigateur: TestClient, email: str = "client.un@exemple.test") -> None:
    reponse = navigateur.post("/connexion", data={"email": email, "password": "motdepasse"})
    assert reponse.status_code == 303
