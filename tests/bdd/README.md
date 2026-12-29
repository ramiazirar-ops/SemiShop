# tests/bdd

Scénarios Behave (Gherkin en français) de votre équipe : `features/*.feature` pour les scénarios, `steps/*.py` pour les étapes, `environment.py` pour l'initialisation commune (adresse de l'API, session HTTP).

Chaque fichier `.feature` commence par `# language: fr`. Lancez-les depuis la racine du dépôt avec `python lancer.py bdd` ; `--a-blanc` vérifie que chaque étape est définie sans interroger l'application. Le seul scénario fourni est un exemple de branchement : il ne remplace aucun cas de test à concevoir.
