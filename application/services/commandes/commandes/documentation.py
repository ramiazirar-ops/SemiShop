"""Elements de documentation OpenAPI partages par les routes."""

from typing import Any

from pydantic import BaseModel

from commandes.schemas import Erreur

REPONSES_ERREURS: dict[int | str, dict[str, Any]] = {
    400: {"model": Erreur, "description": "Requete invalide"},
    404: {"description": "Ressource introuvable"},
    409: {"model": Erreur, "description": "Conflit"},
    422: {"model": Erreur, "description": "Regle metier non respectee"},
    500: {"model": Erreur, "description": "Erreur interne"},
    503: {"model": Erreur, "description": "Catalogue injoignable"},
}


def corps_de_requete(modele: type[BaseModel]) -> dict[str, Any]:
    """Description du corps JSON attendu, pour les routes qui lisent le corps elles-memes."""
    return {
        "requestBody": {
            "required": True,
            "content": {"application/json": {"schema": modele.model_json_schema()}},
        }
    }
