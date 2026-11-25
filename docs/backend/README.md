# Starehe Backend Developer Setup Guide

## Architecture Overview
getStarehe is a multi-tenant hospitality modular monolith built with:
- **Django 5.2 LTS** + **Django REST Framework**
- **PostgreSQL 16** with Row-Level Security (RLS)
- **Redis 7** (Caching, sessions, Celery broker)
- **Celery 5.4+** (Outbox event dispatcher, asynchronous background tasks)
- **`uv`** for deterministic dependency management

---

## Local Development Setup

### 1. Prerequisites
- Python 3.12 (`uv python install 3.12`)
- Docker & Docker Compose
- `uv` package manager (`curl -LsSf https://astral.sh/uv/install.sh | sh`)

### 2. Environment Setup
```bash
# Clone and enter repo
cd getStareheBE

# Sync dependencies with uv
uv sync

# Launch Dockerized services (PostgreSQL, PgBouncer, Redis, MinIO, Mailpit)
make up

# Run database migrations
make migrate

# Start local dev server
python backend/manage.py runserver
```

---

## Developer Commands (`Makefile`)

| Command | Description |
|---|---|
| `make up` | Start all local docker containers |
| `make down` | Stop all local docker containers |
| `make test` | Run pytest test suite |
| `make lint` | Run Ruff linter on `backend/` |
| `make format` | Format python files with Ruff |
| `make typecheck` | Run mypy type checking in strict mode on `core/` |
| `make import-lint` | Enforce modular monolith import boundary rules |
| `make check-deploy` | Run Django deployment security validation |
| `make schema` | Export OpenAPI 3.1 schema to `schema.yaml` |

---

## Container Architecture (Production-Neutral)

| Service | Image | Port | Description |
|---|---|---|---|
| `web` | `python:3.12-slim` | 8000 | ASGI application server (Gunicorn + Uvicorn) |
| `realtime` | `python:3.12-slim` | 8001 | Realtime Server-Sent Events (SSE) server |
| `worker` | `python:3.12-slim` | - | Celery asynchronous worker process |
| `beat` | `python:3.12-slim` | - | Celery Beat periodic scheduler |
| `postgres` | `postgres:16-alpine` | 5432 | Primary relational database with RLS |
| `pgbouncer` | `edoburu/pgbouncer` | 6432 | Connection pooler (`pool_mode = transaction`) |
| `redis` | `redis:7-alpine` | 6379 | Distributed in-memory cache and Celery broker |
| `minio` | `minio/minio` | 9000/9001 | S3-compatible local asset object store |
| `mailpit` | `axllent/mailpit` | 1025/8025 | Local test email SMTP and web mailbox |
