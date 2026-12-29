"""Exemple de test de charge Locust : un seul parcours de lecture.

ATTENTION - limitation de debit : la passerelle applique une limitation de
debit par adresse IP sur le prefixe /api (voir la fiche d'environnement de
recette, rubrique sur la limitation de debit). Au-dela du seuil, elle repond
429 hors du format commun d'erreur. Un 429 mesure donc la passerelle, pas
l'application : ne le melangez pas avec les erreurs applicatives dans vos
conclusions, et notez-le parmi les limites de mesure. Montez la charge par
paliers et relevez le seuil observe.
"""

from locust import HttpUser, between, task


class VisiteurCatalogue(HttpUser):
    """Un visiteur anonyme qui consulte la premiere page du catalogue."""

    wait_time = between(1, 3)

    @task
    def lire_catalogue(self):
        with self.client.get(
            "/api/catalogue/produits",
            params={"page": 0, "taille": 5},
            name="GET /api/catalogue/produits",
            catch_response=True,
        ) as reponse:
            if reponse.status_code == 429:
                reponse.failure("429 : limitation de debit de la passerelle")
            elif reponse.status_code != 200:
                reponse.failure("statut %s" % reponse.status_code)
            else:
                try:
                    liste = reponse.json().get("contenu")
                except ValueError:
                    liste = None
                if not isinstance(liste, list):
                    reponse.failure("champ 'contenu' absent ou non liste")
