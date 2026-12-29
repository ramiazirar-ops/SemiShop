"""Sondes de sante et informations de version."""

from collections.abc import Callable

from fastapi import FastAPI

from semishop_commun import config
from semishop_commun.json_io import JsonReponse

ROLES = {
    "catalogue": "referentiel",
    "commandes": "metier",
    "passerelle": "passerelle",
    "boutique": "boutique",
}


def installer_sante(
    app: FastAPI,
    verifier_base: Callable[[], bool] | None = None,
    *,
    avec_composants: bool = False,
) -> None:
    """Ajoute `/actuator/health` (alias `/health`), liveness, readiness et `/actuator/info`.

    `verifier_base` renvoie True quand la base repond ; sans elle, le service est toujours UP.
    Avec `avec_composants`, la reponse 200 detaille aussi l'etat de la base.
    """

    def base_disponible() -> bool:
        if verifier_base is None:
            return True
        try:
            return bool(verifier_base())
        except Exception:
            return False

    def sante() -> JsonReponse:
        if not base_disponible():
            return JsonReponse({"status": "DOWN"}, status_code=503)
        corps: dict[str, object] = {"status": "UP"}
        if avec_composants and verifier_base is not None:
            corps["components"] = {"db": {"status": "UP"}}
        return JsonReponse(corps)

    def vivacite() -> JsonReponse:
        return JsonReponse({"status": "UP"})

    def disponibilite() -> JsonReponse:
        if not base_disponible():
            return JsonReponse({"status": "DOWN"}, status_code=503)
        return JsonReponse({"status": "UP"})

    def informations() -> JsonReponse:
        service = config.service_courant()
        return JsonReponse(
            {
                "app": {
                    "name": f"SemiShop {service.capitalize()}",
                    "role": ROLES.get(service, service),
                    "version": config.lire_version(),
                }
            }
        )

    for chemin, fonction in (
        ("/actuator/health", sante),
        ("/health", sante),
        ("/actuator/health/liveness", vivacite),
        ("/actuator/health/readiness", disponibilite),
        ("/actuator/info", informations),
    ):
        app.add_api_route(chemin, fonction, methods=["GET"], include_in_schema=False)
