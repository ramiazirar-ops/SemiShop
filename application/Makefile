# SemiShop - orchestration locale (Linux, macOS, Git Bash, WSL). "make help" liste les cibles.

SHELL := /bin/bash
COMPOSE := docker compose -f docker-compose.yml -f docker-compose.override.yml
OBS := -f docker-compose.observability.yml
PYTHON ?= python
MODULES := commun services/catalogue services/commandes services/passerelle services/boutique

.DEFAULT_GOAL := help
.PHONY: help env up up-obs build down logs ps reset test lint clean

help: ## Affiche cette aide
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN{FS=":.*?## "}{printf "  %-10s %s\n", $$1, $$2}'

env: ## Cree .env depuis .env.example s'il n'existe pas
	@test -f .env || (cp .env.example .env && echo "cree .env depuis .env.example")

up: env ## Demarre SemiShop (postgres, catalogue, commandes, passerelle, boutique)
	@mkdir -p donnees
	$(COMPOSE) up -d --build --wait

up-obs: env ## Demarre SemiShop, Prometheus et Grafana
	@mkdir -p donnees
	$(COMPOSE) $(OBS) up -d --build --wait

build: env ## Construit les images sans demarrer
	$(COMPOSE) build

down: ## Arrete et supprime les conteneurs (garde les volumes)
	$(COMPOSE) $(OBS) down --remove-orphans

logs: ## Suit les journaux de tous les services
	$(COMPOSE) $(OBS) logs -f --tail=100

ps: ## Liste l'etat des conteneurs
	$(COMPOSE) $(OBS) ps

reset: ## Remet l'etat initial (jeu standard) ; JEU=etendu ou JEU=volumineux pour un autre jeu
	@JEU="$(or $(JEU),standard)"; \
	docker ps --filter "name=^semishop-postgres$$" --format '{{.Names}}' | grep -q . \
		|| { echo "La pile n'est pas demarree. Lancez d'abord : make up"; exit 1; }; \
	if [ "$$JEU" = "volumineux" ] && { [ ! -f infra/postgres/jeux/volumineux/metier.sql ] || [ ! -f donnees/utilisateurs-charge.json ]; }; then \
		echo "== generation du jeu volumineux (mot de passe de charge : MOT_DE_PASSE_CHARGE, sinon Recette-Charge-2026) =="; \
		$(PYTHON) outils/generer_jeu_volumineux.py || exit 1; \
	fi; \
	for base in metier referentiel; do \
		[ -f "infra/postgres/jeux/$$JEU/$$base.sql" ] || { echo "Jeu introuvable : infra/postgres/jeux/$$JEU/$$base.sql"; exit 1; }; \
		echo "== chargement de $$base.sql (jeu $$JEU) =="; \
		docker cp "infra/postgres/jeux/$$JEU/$$base.sql" semishop-postgres:/tmp/jeu.sql || exit 1; \
		docker exec semishop-postgres psql -q -o /dev/null -v ON_ERROR_STOP=1 -U semishop -d "$${base}_db" -f /tmp/jeu.sql; \
		code=$$?; \
		docker exec semishop-postgres rm -f /tmp/jeu.sql; \
		[ $$code -eq 0 ] || exit $$code; \
	done; \
	echo "  produits : $$(docker exec semishop-postgres psql -tAq -U semishop -d referentiel_db -c 'SELECT count(*) FROM produit') ; clients : $$(docker exec semishop-postgres psql -tAq -U semishop -d metier_db -c 'SELECT count(*) FROM client') ; commandes : $$(docker exec semishop-postgres psql -tAq -U semishop -d metier_db -c 'SELECT count(*) FROM commande')"; \
	echo "Etat initial retabli : jeu $$JEU."

test: ## Lance les tests unitaires du socle et de chaque service
	@for m in $(MODULES); do \
		echo "== pytest : $$m =="; \
		( cd $$m && $(PYTHON) -m pytest ) || exit 1; \
	done

lint: ## ruff, formatage et mypy sur chaque module
	@for m in $(MODULES); do \
		echo "== lint : $$m =="; \
		( cd $$m && $(PYTHON) -m ruff check . && $(PYTHON) -m ruff format --check . && $(PYTHON) -m mypy ) || exit 1; \
	done

clean: ## Arrete tout et supprime les volumes (remise a zero complete)
	$(COMPOSE) $(OBS) down -v --remove-orphans
