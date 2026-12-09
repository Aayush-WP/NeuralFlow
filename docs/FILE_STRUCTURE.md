# NeuralFlow — Repository File Structure

Last updated: 2026-12-09

Status: Phase 1 M1–M5 implemented and verified. This document distinguishes existing files from planned application structure.

## Actual repository structure

```text
NeuralFlow/
├── AGENTS.md
├── HANDOFF_TEMPLATE.md
├── .gitignore
├── .env.example
├── compose.yaml
├── pyproject.toml
├── requirements.txt
├── alembic.ini
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 20261209_0001_initial.py
├── src/
│   └── neuralflow/
│       ├── __init__.py
│       ├── config.py
│       ├── main.py
│       ├── api/
│       │   ├── __init__.py
│       │   ├── app.py
│       │   ├── dependencies.py
│       │   ├── schemas/
│       │   │   ├── __init__.py
│       │   │   └── jobs.py
│       │   └── routes/
│       │       ├── __init__.py
│       │       ├── health.py
│       │       └── jobs.py
│       ├── db/
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── engine.py
│       │   ├── models/
│       │   │   ├── __init__.py
│       │   │   ├── attempts.py
│       │   │   └── jobs.py
│       │   ├── repositories/
│       │   │   ├── __init__.py
│       │   │   └── jobs.py
│       │   ├── readiness.py
│       │   └── session.py
│       └── jobs/
│           ├── __init__.py
│           ├── errors.py
│           ├── models.py
│           ├── state_machine.py
│           ├── types.py
│           └── validation.py
├── tests/
│   ├── unit/
│   │   ├── test_app.py
│   │   ├── test_config.py
│   │   ├── test_db_infrastructure.py
│   │   ├── test_health_routes.py
│   │   ├── test_http_api.py
│   │   ├── test_job_routes.py
│   │   └── test_job_service.py
│   └── integration/
│       ├── conftest.py
│       ├── test_database_migrations.py
│       ├── test_job_persistence.py
│       ├── test_state_transitions.py
│       └── test_compare_and_set.py
└── docs/
    ├── README_DOCUMENTATION.md
    ├── PROJECT_STATUS.md
    ├── ARCHITECTURE.md
    ├── FILE_STRUCTURE.md
    ├── CHANGELOG.md
    ├── DECISIONS.md
    ├── CONTRIBUTIONS.md
    ├── CHALLENGES.md
    └── SESSION_LOG.md
```

The following are intentionally excluded from this tree:

- `.git/`: Git internal repository data.
- `.venv/`: Local Python virtual environment.
- `.env`: Local credentials and environment configuration; must never be committed.
- `.ruff_cache/`: Generated Ruff cache.

## File responsibility register

| Path | Responsibility | Status | Origin |
|---|---|---|---|
| `AGENTS.md` | Instructions and working conventions for coding agents | Existing | AI-assisted planning; user reviewed |
| `HANDOFF_TEMPLATE.md` | Template for transferring project context between sessions and agents | Existing | AI-assisted planning |
| `.gitignore` | Excludes secrets, virtual environments, caches and generated files | Existing | AI-assisted setup; user configured |
| `.env.example` | Documents required local environment variables using placeholders | Existing | AI-assisted setup; user configured |
| `compose.yaml` | Defines PostgreSQL and Valkey services | Existing | AI-assisted setup; user created |
| `pyproject.toml` | Pytest and Ruff project configuration | Existing | AI-assisted setup; user created |
| `requirements.txt` | Python dependency declarations | Existing | AI-assisted setup; user created |
| `alembic.ini` | Alembic migration configuration | Implemented M2 | AI-generated; awaiting user review |
| `alembic/` | Versioned database migrations | Implemented M2 | AI-generated; awaiting user review |
| `docs/README_DOCUMENTATION.md` | Explains the documentation system | Existing | AI-assisted planning |
| `docs/PROJECT_STATUS.md` | Tracks current phase and completion status | Existing | AI-assisted planning; user updated |
| `docs/ARCHITECTURE.md` | Records system architecture and component interactions | Existing | AI-assisted planning |
| `docs/FILE_STRUCTURE.md` | Tracks actual and planned repository paths | Existing | AI-assisted planning; user updates |
| `docs/CHANGELOG.md` | Records meaningful project changes | Existing | AI-assisted planning |
| `docs/DECISIONS.md` | Records architectural and implementation decisions | Existing | AI-assisted planning |
| `docs/CONTRIBUTIONS.md` | Tracks user, AI-agent and other contributions | Existing | AI-assisted planning |
| `docs/CHALLENGES.md` | Records technical issues, investigation and resolutions | Existing | AI-assisted planning |
| `docs/SESSION_LOG.md` | Records work completed during each session | Existing | AI-assisted planning |
| `src/neuralflow/db/` | SQLAlchemy engine, sessions, metadata, and readiness | Implemented M2 | AI-generated; awaiting user review |
| `src/neuralflow/jobs/` | Independent job domain models, validation, and state machine | Implemented M3 | AI-generated; awaiting user review |
| `src/neuralflow/jobs/service.py` | Job application service | Implemented M4 | AI-generated; awaiting user review |
| `src/neuralflow/api/routes/jobs.py` | Initial job REST endpoints | Implemented M4 | AI-generated; awaiting user review |
| `src/neuralflow/db/models/` | SQLAlchemy job and attempt models | Implemented M4 | AI-generated; awaiting user review |
| `src/neuralflow/db/repositories/` | SQLAlchemy job repository | Implemented M4 | AI-generated; awaiting user review |
| `tests/integration/test_state_transitions.py` | PostgreSQL retry and attempt-fencing tests | Implemented M5 | AI-generated; awaiting user review |
| `tests/integration/test_compare_and_set.py` | PostgreSQL stale-write concurrency test | Implemented M5 | AI-generated; awaiting user review |
| `tests/unit/test_http_api.py` | ASGI HTTP checks for health, readiness, and cancellation conflict responses | Implemented M5 | AI-generated; awaiting user review |
| `tests/integration/` | PostgreSQL-backed migration tests | Implemented M2 | AI-generated; awaiting user review |

## Planned application structure

The following paths are planned, not implemented:

```text
src/
└── neuralflow/
    ├── api/
    ├── db/
    ├── jobs/
    ├── queue/
    ├── scheduler/
    ├── workers/
    ├── ml/
    └── dashboard/

scripts/
├── train_model.py
└── run_benchmark.py

tests/
├── unit/
└── integration/
