
# Project Status

Last updated: 2026-12-09

## Current phase

**Phase 1 — Backend foundation**

Status: In progress — M1–M5 implemented and verified, including PostgreSQL integration and HTTP transport coverage. Worker and scheduler work remains deferred.

M1 (project skeleton, configuration, and FastAPI application factory) is implemented and unit-tested.

## Verified environment

- Host OS: Windows 11 Home Single Language
- Development environment: WSL2
- Linux distribution: Ubuntu 24.04.5 LTS
- Python: 3.12.3
- Virtual environment: `.venv`
- Git: 2.43.0
- Docker Engine: 29.10.1
- Docker Compose: 5.8.1
- CPU: Intel Core i7-12700H, 14 cores / 20 logical processors
- Host RAM: approximately 16 GB

## Infrastructure

| Component | Version | Status |
|---|---|---|
| PostgreSQL | 17 Alpine | Running and healthy |
| Valkey | 8 Alpine | Running and healthy |
| Docker Compose | 5.8.1 | Working |

Verified:
- PostgreSQL accepts connections.
- PostgreSQL responds to `SELECT 1`.
- Valkey responds to `PING`.
- Python SQLAlchemy/Psycopg connection works.
- Python Redis client connection works.

## Python dependencies

Configured in `requirements.txt`:

- FastAPI
- Uvicorn
- SQLAlchemy
- Psycopg
- Redis Python client
- Pydantic Settings
- python-dotenv
- pytest
- HTTPX2 test client
- Ruff

Python dependency consistency check: passed.

## Development tooling

- Ruff linting: passed.
- Ruff formatting check: passed.
- Pytest configuration: defined in `pyproject.toml`.
- Git ignore rules: `.env` and `.venv/` verified.

## Repository structure

- `AGENTS.md`
- `HANDOFF_TEMPLATE.md`
- `docs/`
- `.gitignore`
- `.env.example`
- `compose.yaml`
- `pyproject.toml`
- `requirements.txt`

## Completed work

- WSL2 and Ubuntu configured.
- Git installed and identity configured.
- Initial documentation commit created.
- Python virtual environment created.
- Docker Engine and Compose installed inside WSL.
- PostgreSQL and Valkey configured through Compose.
- Database and cache connectivity verified.
- Python dependencies installed.
- Ruff and pytest project configuration added.
- Alembic dependency and migration configuration added.
- Job domain types, bounded validation, and independent state-machine logic added.
- Job persistence models, repositories, service layer, and initial REST routes added.

## Phase 1 progress

### M1 — Project skeleton, configuration, and FastAPI factory

Status: Implemented and verified.

Implemented:
- `src/neuralflow/` package structure.
- Typed environment-backed settings.
- FastAPI application factory.
- Separate `/healthz` process-liveness endpoint.
- Separate `/readyz` dependency-readiness endpoint.
- PostgreSQL-free unit tests.

Verification:
- `.venv/bin/python -m pytest tests/unit -q` — passed, 4 tests.
- `.venv/bin/python -m ruff check .` — passed.
- `.venv/bin/python -m ruff format --check .` — passed.

### Remaining milestones

- M2: SQLAlchemy database infrastructure and Alembic migrations — implemented and PostgreSQL-verified.
- M3: Job domain models, bounded validation, and independent state machine — implemented and unit-verified.
- M4: Job persistence, service layer, and initial REST endpoints — implemented and PostgreSQL-verified.
- M5: Integration testing, retries, attempt fencing, and cancellation correctness — implemented and PostgreSQL-verified; HTTP 409 behavior verified through the ASGI app.

Worker registration and `GET /v1/workers` remain deferred to the worker implementation phase.

### M2 verification note

The live PostgreSQL migration and readiness checks passed through the integration suite after Docker
daemon access was granted. The initial unprivileged shell could not access the socket; see resolved
CH-005 is resolved. HTTP route coverage now includes ASGI requests executed outside the restricted
sandbox; CH-006 is resolved.

### M3 verification note

The M3 domain and validation suite passes without PostgreSQL, Valkey, FastAPI, or Docker.
The state machine enforces a maximum of three attempts, attempt fencing, legal transitions,
lease-expiry retries, and non-terminal cancellation.

### M4 verification note

M4 unit tests cover service behavior and route error mapping with repository fakes. The Alembic
offline SQL includes `jobs` and `job_attempts`. PostgreSQL-backed persistence verification passed
with the live PostgreSQL service. HTTP transport coverage is verified in `tests/unit/test_http_api.py`.

### M5 verification note

M5 adds compare-and-set repository updates and service-level fenced transitions. Current code also
persists attempt rows with each fenced transition, persists result/error/lease fields, enforces the
three-attempt ceiling, and rolls back failed persistence transactions. The full suite passed with
live PostgreSQL and HTTP transport coverage (44 tests). Cancellation retains the worker ID for
active work and records the attempt as cancelled per D-019.

### Latest full verification

- `.venv/bin/python -m pytest tests/integration -q -rs` — 7 passed.
- `.venv/bin/python -m pytest -q -rs` outside the restricted sandbox — 44 passed, no skips.
- `.venv/bin/python -m ruff check .` — passed.
- `.venv/bin/python -m ruff format --check .` — passed.
- `.venv/bin/python -m pip check` — passed.
- `.venv/bin/alembic -c alembic.ini upgrade head --sql` — passed.
- `git diff --check` — passed.
