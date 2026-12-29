# tests/charge

Scripts de charge Locust de votre équipe. `locustfile.py` est un exemple minimal : un visiteur qui lit la première page du catalogue.

Lancez-le avec `python lancer.py charge --utilisateurs 5 --duree 60s` ; les rapports (CSV, HTML) arrivent dans `rapports/charge/`. Lisez avant la rubrique sur la limitation de débit de la passerelle dans `fiche-environnement-de-recette.md` : un code 429 mesure la passerelle, pas l'application.
