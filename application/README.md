---
titre: "Application SemiShop 1.0.0-rc1"
type: "lab"
version: "1.0.0-rc1"
date_maj: "2026-12-04"
formation: "Projet fil rouge - POEC Testeurs logiciels"
auteur: "Adrien Vossough"
---

# Application SemiShop 1.0.0-rc1

SemiShop est la boutique en ligne de matériel informatique reconditionné que vous qualifiez. Ce dossier contient son code, sa base de données, ses fichiers Docker Compose et les scripts qui la démarrent sur votre poste. La version livrée est celle du fichier `VERSION` : `1.0.0-rc1`.

Vous lisez ce code pour comprendre ce que fait l'application, préparer vos tests et situer une anomalie. Vous ne le modifiez pas : une anomalie se déclare, elle ne se corrige pas.

## Les quatre services

| Service | Rôle | Port sur votre poste |
| --- | --- | --- |
| `passerelle` | Entrée unique : authentification, limitation de débit, routage de l'API vers les autres services, relais des pages de la boutique | 80 et 8083 |
| `boutique` | Interface web pour les clients et pour le back-office (pages HTML produites côté serveur) | 8084 |
| `catalogue` | Produits, catégories, prix, stock | 8081 |
| `commandes` | Panier, commandes, paiements, clients, administration des commandes | 8082 |

Deux bases logiques se partagent un même serveur PostgreSQL : `referentiel_db` pour le catalogue, `metier_db` pour les commandes.

```mermaid
flowchart LR
    t_nav["Navigateur"] -->|"HTTP"| t_pass["passerelle"]
    t_pass -->|"pages"| t_bout["boutique"]
    t_bout -->|"API"| t_pass
    t_pass -->|"API produits"| t_cat["catalogue"]
    t_pass -->|"API commandes"| t_cmd["commandes"]
    t_cmd -->|"HTTP"| t_cat
    t_cat -->|"SQL"| t_ref[("referentiel_db")]
    t_cmd -->|"SQL"| t_met[("metier_db")]
```

## Arborescence

| Chemin | Contenu |
| --- | --- |
| `services/passerelle/` | Service `passerelle` : routes d'authentification, de catalogue, de panier, de commandes et d'administration, jetons, limiteur de débit |
| `services/boutique/` | Service `boutique` : vues publiques, compte client et administration, gabarits HTML, feuilles de style, scripts, images des produits |
| `services/catalogue/` | Service `catalogue` : routes, règles, accès SQL, validation des produits et des catégories |
| `services/commandes/` | Service `commandes` : routes, règles, accès SQL, totaux, statuts des commandes |
| `services/<service>/tests/` | Tests unitaires du service |
| `commun/` | Bibliothèque partagée `semishop_commun` : format des erreurs, lecture et écriture JSON, journaux, métriques, sondes de santé, accès à PostgreSQL, application des migrations |
| `infra/postgres/` | Création des deux bases, schémas (`migrations/`), jeux de données (`jeux/standard`, `jeux/etendu` ; `jeux/volumineux` n'apparaît qu'après sa génération) |
| `infra/prometheus/` | Configuration de la collecte des métriques (observabilité optionnelle) |
| `infra/grafana/` | Source de données et tableau de bord « SemiShop - Vue d'ensemble » (observabilité optionnelle) |
| `outils/` | Générateur du jeu volumineux (mot de passe des comptes de charge : variable `MOT_DE_PASSE_CHARGE`, `Recette-Charge-2026` si elle est absente) et outil de calcul d'empreinte de mot de passe |
| `donnees/` | Dossier de travail des comptes du jeu volumineux (vide tant que ce jeu n'est pas généré) |
| `docker-compose.yml` | Les cinq conteneurs de base : PostgreSQL et les quatre services. Le projet Docker Compose se nomme `semishop-recette` |
| `docker-compose.override.yml` | Publication des ports de chaque composant sur votre poste |
| `docker-compose.observability.yml` | Conteneurs `semishop-prometheus` et `semishop-grafana`, à ajouter pour observer l'application |
| `.env.example` | Variables d'environnement avec leurs valeurs de recette ; `start.ps1` et `make up` en font une copie `.env`. Les ports publiés se règlent par `HTTP_PORT` (passerelle, 80 par défaut) et `GRAFANA_PORT` (3000 par défaut) |
| `start.ps1`, `reinitialiser.ps1`, `init-data.ps1`, `destroy.ps1`, `Makefile` | Démarrage, remise à l'état initial, chargement d'un jeu de données, suppression de l'environnement |
| `VERSION` | Numéro de version de l'application |

## Où lire quoi

Chaque service a la même organisation : le nom du fichier indique son rôle.

| Vous cherchez | Où regarder |
| --- | --- |
| Les adresses de l'API et leurs paramètres | `routes_*.py` de chaque service |
| Les règles de gestion (calculs, états, contrôles) | `service_*.py`, `validation.py`, `totaux.py` et `statuts.py` dans `commandes/` et `catalogue/` |
| Les requêtes SQL | `depot_*.py` de `catalogue/` et de `commandes/` |
| La structure de la base | `infra/postgres/migrations/<base>/V1__schema.sql` |
| Les données de départ | `infra/postgres/jeux/<jeu>/referentiel.sql` et `metier.sql` |
| Les pages et les formulaires | `services/boutique/boutique/templates/` ; le comportement de chaque page est dans `vues_public.py`, `vues_compte.py` et `vues_admin.py` |
| Les comptes de recette et les droits | `services/passerelle/passerelle/utilisateurs.json`, `utilisateurs.py`, `securite.py`, `jwt_service.py` |
| La limitation de débit | `services/passerelle/passerelle/limiteur.py` |
| Les réglages lus dans l'environnement | `config.py` de chaque service, et `docker-compose.yml` pour les valeurs fournies |
| Le format commun des erreurs, des journaux et des métriques | `commun/semishop_commun/` : `erreurs.py`, `journaux.py`, `metriques.py` |
| La description de l'API exposée | `modeles_api.py` (passerelle), `documentation.py` et `schemas.py` (commandes), `schemas.py` (catalogue) |

## Démarrer et arrêter

Toutes les commandes se lancent depuis ce dossier. Sous Windows, lancez `docker` et `docker compose` depuis PowerShell, pas depuis Git Bash : la construction des images y échoue. Le détail des prérequis, des comptes de recette, de la remise à l'état initial et des vérifications se trouve dans la [fiche d'environnement de recette](../fiche-environnement-de-recette.md) : suivez-la, elle fait foi.

| Action | PowerShell (Windows) | Linux, macOS |
| --- | --- | --- |
| Démarrer | `.\start.ps1` | `make up` |
| Démarrer avec Prometheus et Grafana | `.\start.ps1 -Mode obs` | `make up-obs` |
| Arrêter, en conservant les données | `.\start.ps1 -Down` | `make down` |
| Remettre à l'état initial | `.\reinitialiser.ps1` | `make reset` |
| Supprimer l'environnement et ses données | `.\destroy.ps1` (`-Images` supprime en plus les quatre images `semishop/...`, jamais celles de PostgreSQL, Prometheus ou Grafana) | `make clean` |

## Adresses utiles

Les adresses ci-dessous supposent le port 80 pour la passerelle, celui de `.env.example`. Si ce port est pris sur votre poste, `HTTP_PORT` dans `.env` le remplace (par exemple `18080` : `http://localhost:18080/`) ; le port direct `8083` de la passerelle reste disponible.

| Ressource | Adresse |
| --- | --- |
| Boutique | `http://localhost/` |
| API | `http://localhost/api` |
| Documentation OpenAPI (page interactive) | `http://localhost/swagger-ui.html` |
| Documentation OpenAPI (JSON) | `http://localhost/v3/api-docs` |
| Santé de la passerelle | `http://localhost/actuator/health` |
| Métriques de la passerelle | `http://localhost/actuator/prometheus` |
| Accès direct aux services | `http://localhost:8081` (catalogue), `8082` (commandes), `8083` (passerelle), `8084` (boutique) |
| Prometheus (avec `-Mode obs` ou `make up-obs`) | `http://localhost:9090/` |
| Grafana (avec `-Mode obs` ou `make up-obs`) | `http://localhost:3000/` (ou le port de `GRAFANA_PORT`) |

Grafana (conteneur `semishop-grafana`, source de données Prometheus préconfigurée) s'ouvre en lecture sans compte sur le tableau de bord « SemiShop - Vue d'ensemble » : débit, taux d'erreur et temps de réponse de chaque service, commandes créées, mouvements de stock, état des services. Les mêmes chemins `/actuator/health`, `/swagger-ui.html`, `/v3/api-docs` et `/actuator/prometheus` répondent sur l'adresse directe de chaque service.

## Version

La version `1.0.0-rc1` est lue dans `VERSION`. Chaque service la renvoie sur `/actuator/info`, ce qui permet de vérifier qu'un test porte bien sur la version attendue.
