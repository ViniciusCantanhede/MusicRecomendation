# Makefile para facilitar uso do Docker Compose

SHELL := /bin/sh

# Variáveis
COMPOSE := docker compose -f docker-compose.yml
SERVICE ?= api

.PHONY: help build build-nc up down restart logs logs-all ps start stop shell bash sh clean prune images pull

help: ## Mostra esta ajuda
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

build: ## Build das imagens
	$(COMPOSE) build

build-nc: ## Build sem cache
	$(COMPOSE) build --no-cache

up: ## Sobe os serviços em background
	$(COMPOSE) up -d

down: ## Para e remove containers, redes e orfãos
	$(COMPOSE) down --remove-orphans

restart: ## Reinicia um serviço (SERVICE=api por padrão)
	$(COMPOSE) restart $(SERVICE)

logs: ## Logs contínuos do serviço (SERVICE=api)
	$(COMPOSE) logs -f $(SERVICE)

logs-all: ## Logs contínuos de todos os serviços
	$(COMPOSE) logs -f

ps: ## Lista containers do compose
	$(COMPOSE) ps

start: ## Inicia um serviço parado (SERVICE=api)
	$(COMPOSE) start $(SERVICE)

stop: ## Para um serviço (SERVICE=api)
	$(COMPOSE) stop $(SERVICE)

shell: sh ## Entra no container com sh (alias de sh)

bash: ## Entra no container com bash (SERVICE=api)
	$(COMPOSE) exec $(SERVICE) bash || $(COMPOSE) exec $(SERVICE) sh

sh: ## Entra no container com sh (SERVICE=api)
	$(COMPOSE) exec $(SERVICE) sh

clean: ## Remove containers, redes, volumes e orfãos (cuidado!)
	$(COMPOSE) down -v --remove-orphans

prune: ## Limpa imagens/volumes não usados (global, requer confirmação)
	docker system prune -a

images: ## Lista imagens relacionadas
	docker images | grep -E 'recomendacao|api|<none>' || true

pull: ## Faz pull das imagens definidas no compose (se houver)
	$(COMPOSE) pull || true

jupyter: ## Inicia Jupyter Notebook no container
	$(COMPOSE) exec $(SERVICE) jupyter notebook --ip=0.0.0.0 --port=8888 --no-browser --allow-root


