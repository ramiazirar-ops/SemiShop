---
titre: "Projet de base SemiShop : dépôt d'équipe"
type: "lab"
version: "0.5.0"
date_maj: "2026-12-04"
formation: "Projet fil rouge - POEC Testeurs logiciels"
auteur: "Adrien Vossough"
---

# Projet de base SemiShop : dépôt d'équipe

Ce dossier est le point de départ du dépôt Git de votre équipe. Il contient l'application SemiShop, prête à démarrer, et l'ossature où vous ajoutez vos tests, vos analyses et vos rapports.

Il montre comment brancher chaque outil sur l'application, avec un seul exemple minimal par outil : la page d'accueil s'affiche, le catalogue renvoie une liste, la passerelle est en bonne santé. Il ne traite aucune exigence du sujet à votre place : les cas de test, les scénarios et les suites sont à écrire par votre équipe.

**Règle : le dossier `application/` ne se modifie pas.** Vous le démarrez, vous l'observez, vous le testez ; vous ne changez ni son code ni sa configuration. Une anomalie se déclare, elle ne se corrige pas.

## Ce que contient le dépôt

| Élément | Rôle |
| --- | --- |
| `application/` | SemiShop 1.0.0-rc1 : code, fichiers Docker Compose, scripts de démarrage. À ne pas modifier |
| `fiche-environnement-de-recette.md` | Démarrage, adresses, comptes de recette, remise à l'état initial, accès à la base, métriques, journaux |
| `lancer.py` | Point d'entrée unique des commandes de test |
| `config/parametres.py` | Lecture des variables d'environnement (adresse, comptes de recette) |
| `tests/bdd/` | Scénarios Behave en français : un `.feature`, ses étapes, `environment.py` |
| `tests/robot/` | Suites Robot Framework : interface (SeleniumLibrary), API (RequestsLibrary), ressource commune |
| `tests/charge/` | Test de charge Locust : un parcours de lecture |
| `tests/manuel/` | Cas de test manuels |
| `donnees/` | Générateur de jeu de données, ses tests unitaires, une requête SQL de contrôle |
| `ci/` | Définitions d'intégration continue pour GitHub Actions et GitLab CI |
| `cadrage/`, `rapports/`, `memoire/` | Dossiers prévus par l'arborescence imposée du projet, avec le modèle Word à y utiliser |

Le mot « bdd » de `lancer.py` désigne Behave (Behavior Driven Development), pas une base de données.

## Prérequis du poste

| Élément | Version |
| --- | --- |
| Python | 3.11 ou plus récent |
| Docker avec Compose | Docker Desktop, ou Docker Engine avec le plugin Compose |
| Git | Une version récente |
| Navigateur | Chrome, Firefox ou Edge, à jour |
| Accès réseau | À Internet pour installer les paquets, télécharger les images Docker au premier démarrage et laisser Selenium récupérer le pilote du navigateur |

La borne de Python vient de Locust, qui exige 3.11.

## Installation des dépendances de test

Depuis la racine de votre dépôt :

```text
python -m venv .venv
.venv\Scripts\Activate.ps1      (PowerShell, Windows)
source .venv/bin/activate       (Linux, macOS)
python -m pip install -r requirements.txt
```

Si PowerShell refuse d'exécuter `Activate.ps1` (politique d'exécution), autorisez les scripts pour cette fenêtre seulement : `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned`, puis relancez l'activation. Vous savez que l'environnement est actif quand l'invite commence par `(.venv)`.

Les versions des outils sont épinglées dans `requirements.txt`. Si vous les changez, notez-le dans votre plan de test.

## Démarrer et arrêter l'application

Les commandes se lancent depuis le dossier `application/`. Le détail des adresses, des comptes et des vérifications est dans la [fiche d'environnement de recette](fiche-environnement-de-recette.md).

| Action | PowerShell (Windows) | Linux, macOS |
| --- | --- | --- |
| Démarrer | `.\start.ps1` | `make up` |
| Vérifier que la passerelle répond | `curl.exe http://localhost/actuator/health` | `curl http://localhost/actuator/health` |
| Arrêter, en conservant les données | `.\start.ps1 -Down` | `make down` |
| Remettre à l'état initial | `.\reinitialiser.ps1` (`-Jeu etendu` ou `-Jeu volumineux` pour un autre jeu) | `make reset` (`JEU=etendu` ou `JEU=volumineux`) |
| Supprimer l'environnement et ses données | `.\destroy.ps1` | `make clean` |
| Démarrer avec Prometheus et Grafana | `.\start.ps1 -Mode obs` | `make up-obs` |

```text
cd application
.\start.ps1
cd ..
```

Le premier démarrage télécharge et construit des images : prévoyez quelques minutes. Sous Linux et macOS, `make up` se lance aussi depuis `application/`.

Sous Windows, lancez les commandes `docker` et `docker compose` depuis PowerShell, pas depuis Git Bash : la construction des images y échoue. Le projet Docker Compose de l'application se nomme `semishop-recette`.

Si le port 80 de votre poste est déjà pris, votre formateur vous indique un autre port : déclarez-le dans `HTTP_PORT` du fichier `application/.env`, puis adaptez `SEMISHOP_URL` dans le `.env` de votre dépôt de tests (par exemple `http://localhost:18080`). Les adresses de ce document supposent le port 80.

### Vérifier que l'application répond

Quand le démarrage est terminé :

1. `curl.exe http://localhost/actuator/health` (PowerShell) ou `curl http://localhost/actuator/health` (Linux, macOS) répond `{"status":"UP"}`.
2. `http://localhost/` s'affiche dans votre navigateur : c'est la page d'accueil de la boutique.
3. `docker ps` montre cinq conteneurs `semishop-...` en état `healthy` (sept avec Prometheus et Grafana, qui n'affichent pas d'état `healthy`).

Sinon, voir la rubrique « En cas de problème » de la [fiche d'environnement de recette](fiche-environnement-de-recette.md). Ne lancez aucun test avant que ces trois contrôles passent.

## Configuration des tests

L'adresse, les e-mails et les mots de passe de recette ont une valeur par défaut, publique : les tests fonctionnent sans aucun réglage. Les comptes et leurs mots de passe sont dans la [fiche d'environnement de recette](fiche-environnement-de-recette.md).

1. Copiez `.env.example` vers `.env` (utile seulement pour changer une valeur, par exemple l'adresse).
2. Ne versionnez jamais `.env` : le `.gitignore` l'exclut déjà.

| Variable | Contenu |
| --- | --- |
| `SEMISHOP_URL` | Adresse de base de l'application, sans barre finale |
| `SEMISHOP_CLIENT_EMAIL`, `SEMISHOP_CLIENT_MDP` | Premier compte client de recette |
| `SEMISHOP_CLIENT2_EMAIL`, `SEMISHOP_CLIENT2_MDP` | Second compte client de recette |
| `SEMISHOP_GESTIONNAIRE_EMAIL`, `SEMISHOP_GESTIONNAIRE_MDP` | Compte gestionnaire de recette |
| `SEMISHOP_NAVIGATEUR` | `chrome`, `firefox` ou `edge` |
| `SEMISHOP_SANS_AFFICHAGE` | `true` : navigateur sans fenêtre (valeur de l'intégration continue) ; `false` : navigateur visible |

Une variable déjà définie dans l'environnement du système l'emporte sur `.env`. C'est ce qui permet à l'intégration continue de fournir ses propres valeurs.

## Lancer les tests

Application démarrée et environnement venv activé, depuis la racine du dépôt. Toutes les commandes passent par `lancer.py` et écrivent leurs sorties dans `rapports/`.

| Commande | Effet | Sortie |
| --- | --- | --- |
| `python lancer.py donnees` | Génère le jeu de données, lance ses tests unitaires | `rapports/donnees/` |
| `python lancer.py bdd` | Lance les scénarios Behave | `rapports/bdd/` (JUnit) |
| `python lancer.py robot-api` | Lance la suite Robot Framework d'API | `rapports/robot-api/` |
| `python lancer.py robot-ui` | Lance la suite Robot Framework d'interface | `rapports/robot-ui/` |
| `python lancer.py charge` | Lance le test de charge Locust | `rapports/charge/` (CSV, HTML) |
| `python lancer.py tout` | Enchaîne donnees, bdd, robot-api, robot-ui | Tous les dossiers ci-dessus |

Options utiles :

| Option | Effet |
| --- | --- |
| `--navigateur firefox` | Choisit le navigateur des tests d'interface (`robot-ui`, `tout`) |
| `--avec-affichage` | Affiche le navigateur au lieu de le masquer (`robot-ui`, `tout`) |
| `--a-blanc` | Vérifie que les scénarios, suites ou scripts se chargent, sans les exécuter contre l'application : utile avant de pousser, application éteinte (`bdd`, `robot-api`, `robot-ui`, `charge`, `tout`) |
| `--utilisateurs`, `--montee`, `--duree` | Réglages de la charge (`charge`, `tout`) |
| `--avec-charge` | Ajoute la charge à `tout` |

`python lancer.py --help` liste les commandes, `python lancer.py <commande> --help` leurs options.

La charge n'est pas dans `tout` par défaut : elle sollicite l'environnement et se heurte à la limitation de débit de la passerelle (voir la fiche). Lancez-la à dessein.

Chaque outil se lance aussi directement : `behave` depuis `tests/bdd/`, `robot tests/robot/api`, `pytest donnees/tests`. Dans ce cas, seul Behave lit `.env`. Pour Robot Framework et Locust, exportez d'abord les variables dans votre terminal, ou passez par `lancer.py`.

Avant chaque campagne, remettez l'application à l'état initial (`.\reinitialiser.ps1` ou `make reset`, depuis `application/`). Vos tests ne doivent pas dépendre de l'ordre d'utilisation par une autre équipe ou par une exécution précédente.

## Où ranger chaque livrable

Les modèles Word sont dans `ressources/templates/` du cours, numérotés 00 à 16 ; le README de chaque dossier ci-dessous dit lesquels y déposer.

| Livrable | Dossier | Modèle Word |
| --- | --- | --- |
| Dossier de cadrage (registre des questions, matrice, revues, risques, plan de test, planning) | `cadrage/` | `00-dossier-de-qualification.docx` |
| Cas de test manuels | `tests/manuel/` | `10-fiche-de-cas-de-test.docx` |
| Fichiers `.feature` et étapes Behave | `tests/bdd/features/` et `tests/bdd/steps/` | aucun |
| Suites Robot Framework | `tests/robot/ui/` et `tests/robot/api/` | aucun |
| Mots-clés partagés Robot Framework | `tests/robot/resources/` | aucun |
| Scripts de charge | `tests/charge/` | aucun |
| Script de données et tests unitaires | `donnees/` et `donnees/tests/` | aucun |
| Requêtes SQL de contrôle | `donnees/sql/` | aucun |
| Chaîne d'intégration continue | `ci/` | aucun |
| Rapports de défaut, d'avancement, de performance, de clôture ; exports de l'outil de gestion des tests | `rapports/` | `11-rapport-de-defaut.docx`, `12-rapport-d-avancement.docx`, `14-rapport-de-performance.docx`, `13-rapport-de-cloture.docx` |
| Mémoire, journal d'usage de l'IA, soutenance | `memoire/` | `15-plan-du-memoire.docx`, `16-journal-d-usage-de-l-ia.docx` |

Le `.gitignore` exclut le contenu généré de `rapports/`. Quand vous voulez livrer un rapport ou un export, copiez-le dans un sous-dossier daté que vous ajoutez explicitement.

## Intégration continue

`ci/github-actions.yml` se copie dans `.github/workflows/`. `ci/gitlab-ci.yml` se copie à la racine sous le nom `.gitlab-ci.yml`. Les deux démarrent l'application avec les fichiers Docker Compose du dossier `application/`, attendent que la passerelle réponde, appellent `python lancer.py tout`, publient les rapports même si des tests échouent, puis arrêtent l'application.

Les valeurs par défaut de recette suffisent : aucune variable secrète n'est à créer. Le modèle GitLab demande un exécuteur qui autorise le mode privilégié ; l'en-tête de chaque fichier donne les réglages à faire.

## Points d'attention

- Le dossier `application/` ne se modifie pas. Seule exception : sur instruction de votre formateur, les ports publiés dans `application/.env` (`HTTP_PORT`, `GRAFANA_PORT` ; voir la fiche d'environnement de recette).
- Avec `.\start.ps1 -Mode obs`, Prometheus (`http://localhost:9090`) et Grafana (`http://localhost:3000`, lecture sans compte, tableau de bord « SemiShop - Vue d'ensemble ») permettent d'observer l'application pendant vos tests, charge comprise.
- La passerelle limite le débit sur `/api`. Un code 429 mesure la passerelle, pas l'application.
- Les exemples interrogent le catalogue, la santé de la passerelle, l'accueil et la page de connexion. Si un comportement vous semble différent de la documentation, c'est une information à consigner, pas à contourner.
- La sécurité est hors périmètre du projet : n'utilisez pas ces outils pour des tests d'intrusion.
- Aucune donnée réelle de personne dans vos jeux de test.
