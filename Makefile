.PHONY: help up down logs build test lint typecheck format migrate schema schema-diff check-deploy

UV ?= uv
PYTHON ?= $(UV) run python
MANAGE ?= $(PYTHON) backend/manage.py

help:
	@echo "getStarehe Backend Developer CLI"
	@echo "  make up           Start all local containers via docker-compose"
	@echo "  make down         Stop containers"
	@echo "  make test         Run pytest test suite"
	@echo "  make lint         Run Ruff linter"
	@echo "  make format       Format code with Ruff"
	@echo "  make typecheck    Run mypy type checker"
	@echo "  make migrate      Run Django database migrations"
	@echo "  make schema       Export OpenAPI 3.1 schema to schema.yaml"
	@echo "  make schema-diff  Diff schema against tools/openapi specifications"
	@echo "  make check-deploy Run Django deployment check"

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f

build:
	docker compose build

test:
	$(UV) run pytest backend

lint:
	$(UV) run ruff check backend

format:
	$(UV) run ruff format backend

typecheck:
	$(UV) run mypy backend

import-lint:
	$(UV) run lint-imports

migrate:
	$(MANAGE) migrate

schema:
	$(MANAGE) spectacular --file schema.yaml

schema-diff:
	$(PYTHON) backend/core/testing/schema_diff.py

check-deploy:
	DJANGO_SETTINGS_MODULE=config.settings.prod $(MANAGE) check --deploy
