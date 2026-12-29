# donnees

Vos scripts de jeux de données et leurs requêtes de contrôle.

| Élément | Rôle |
| --- | --- |
| `generer_donnees.py` | Exemple de générateur de jeu fictif et déterministe, écrit dans `rapports/donnees/jeu.json`. Il ne charge rien dans l'application : l'injection est à construire par votre équipe |
| `tests/` | Tests unitaires du générateur (`python lancer.py donnees`) |
| `sql/` | Requêtes SQL de contrôle, à rejouer en lecture seule (voir `fiche-environnement-de-recette.md`, rubrique sur l'accès à la base) |

Aucune donnée réelle de personne : adresses dans le domaine `exemple.test`, noms numérotés.
