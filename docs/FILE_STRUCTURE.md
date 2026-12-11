# NeuralFlow — Repository File Structure

Last updated: 2026-12-10

Status: Phase 1 M1–M11 implemented; this document distinguishes existing files from planned application structure.

## Actual repository structure

```text
NeuralFlow/
├── README.md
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
│       ├── 20261209_0001_initial.py
│       ├── 20261209_0002_workers.py
│       └── 20261210_0003_predicted_runtime.py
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
│       │   │   ├── jobs.py
│       │   │   └── workers.py
│       │   └── routes/
│       │       ├── __init__.py
│       │       ├── health.py
│       │       ├── dashboard.py
│       │       ├── dashboard.html
│       │       ├── jobs.py
│       │       └── workers.py
│       ├── db/
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── engine.py
│       │   ├── models/
│       │   │   ├── __init__.py
│       │   │   ├── attempts.py
│       │   │   ├── jobs.py
│       │   │   └── workers.py
│       │   ├── repositories/
│       │   │   ├── __init__.py
│       │   │   ├── jobs.py
│       │   │   └── workers.py
│       │   ├── readiness.py
│       │   └── session.py
│       ├── workers/
│       │   ├── __init__.py
│       │   ├── errors.py
│       │   ├── execution.py
│       │   ├── models.py
│       │   ├── runner.py
│       │   ├── stream.py
│       │   ├── service.py
│       │   └── types.py
│       ├── scheduler/
│       │   ├── __init__.py
│       │   ├── policies.py
│       │   ├── runner.py
│       │   └── service.py
│       ├── ml/
│       │   ├── __init__.py
│       │   ├── benchmark.py
│       │   ├── runtime_model.py
│       │   └── work_features.py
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
│   │   ├── test_dashboard.py
│   │   ├── test_config.py
│   │   ├── test_db_infrastructure.py
│   │   ├── test_health_routes.py
│   │   ├── test_http_api.py
│   │   ├── test_job_routes.py
│   │   ├── test_job_service.py
│   │   ├── test_job_execution.py
│   │   ├── test_worker_service.py
│   │   ├── test_scheduler_policies.py
│   │   ├── test_runtime_model.py
│   │   ├── test_ml_scheduler_policy.py
│   │   └── test_benchmark_replay.py
│   └── integration/
│       ├── conftest.py
│       ├── test_database_migrations.py
│       ├── test_job_persistence.py
│       ├── test_state_transitions.py
│       ├── test_compare_and_set.py
│       ├── test_worker_lifecycle.py
│       ├── test_worker_execution.py
│       └── test_scheduler.py
└── docs/
    ├── BENCHMARKS.md
    ├── PROJECT_GUIDE.md
    ├── assets/
    │   ├── architecture.svg
    │   └── dashboard.png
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
| `README.md` | Project overview, architecture figure, fresh-clone setup, operations, and benchmark links | Implemented | AI-generated; awaiting user review |
| `HANDOFF_TEMPLATE.md` | Template for transferring project context between sessions and agents | Existing | AI-assisted planning |
| `.gitignore` | Excludes secrets, virtual environments, caches and generated files | Existing | AI-assisted setup; user configured |
| `.env.example` | Documents required local environment variables using placeholders | Existing | AI-assisted setup; user configured |
| `compose.yaml` | Defines PostgreSQL and Valkey services | Existing | AI-assisted setup; user created |
| `pyproject.toml` | Pytest and Ruff project configuration | Existing | AI-assisted setup; user created |
| `requirements.txt` | Python dependency declarations | Existing | AI-assisted setup; user created |
| `alembic.ini` | Alembic migration configuration | Implemented M2 | AI-generated; awaiting user review |
| `alembic/` | Versioned database migrations | Implemented M2 | AI-generated; awaiting user review |
| `alembic/versions/20261210_0003_predicted_runtime.py` | Adds nullable prediction duration to persisted jobs | Implemented M11 | AI-generated; awaiting user review |
| `docs/README_DOCUMENTATION.md` | Explains the documentation system | Existing | AI-assisted planning |
| `docs/BENCHMARKS.md` | Documents benchmark methodology, actual results, and limitations | Implemented | AI-generated; awaiting user review |
| `docs/PROJECT_GUIDE.md` | Start-to-finish learning guide for architecture, stack, lifecycle, configuration, files, and limits | Implemented | AI-generated; awaiting user review |
| `docs/assets/architecture.svg` | System architecture diagram used by the README | Implemented | AI-generated; awaiting user review |
| `docs/assets/dashboard.png` | Dashboard screenshot captured from the running application | Implemented | User-provided; AI-assisted README integration |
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
| `src/neuralflow/api/routes/dashboard.py` and `dashboard.html` | Read-only browser dashboard for job and worker status, served by FastAPI | Implemented M10 | AI-generated; awaiting user review |
| `tests/unit/test_dashboard.py` | ASGI check for dashboard serving and API data sources | Implemented M10 | AI-generated; awaiting user review |
| `tests/unit/test_state_machine.py` and `test_job_service.py` | Validate prediction duration and retry clearing | Implemented M11 | AI-generated; awaiting user review |
| `src/neuralflow/db/models/` | SQLAlchemy job and attempt models | Implemented M4 | AI-generated; awaiting user review |
| `src/neuralflow/db/repositories/` | SQLAlchemy job repository | Implemented M4 | AI-generated; awaiting user review |
| `tests/integration/test_state_transitions.py` | PostgreSQL retry and attempt-fencing tests | Implemented M5 | AI-generated; awaiting user review |
| `tests/integration/test_compare_and_set.py` | PostgreSQL stale-write concurrency test | Implemented M5 | AI-generated; awaiting user review |
| `tests/unit/test_http_api.py` | ASGI HTTP checks for health, readiness, cancellation, and worker lifecycle responses | Implemented M5/M6 | AI-generated; awaiting user review |
| `src/neuralflow/workers/` | Worker lifecycle service, bounded child-process execution, per-worker stream consumer, and CLI | Implemented M6/M7 | AI-generated; awaiting user review |
| `src/neuralflow/db/models/workers.py` | Persisted worker identity, status, and heartbeat timestamps | Implemented M6 | AI-generated; awaiting user review |
| `src/neuralflow/db/repositories/workers.py` | Worker registration and lifecycle persistence | Implemented M6 | AI-generated; awaiting user review |
| `src/neuralflow/api/routes/workers.py` | Worker registration, heartbeat, status, and list endpoints | Implemented M6 | AI-generated; awaiting user review |
| `tests/unit/test_worker_service.py` | Worker lifecycle and heartbeat availability unit tests | Implemented M6 | AI-generated; awaiting user review |
| `tests/integration/test_worker_lifecycle.py` | PostgreSQL worker registration and lifecycle coverage | Implemented M6 | AI-generated; awaiting user review |
| `src/neuralflow/workers/execution.py` | Bounded built-in job handlers in killable child processes | Implemented M7 | AI-generated; awaiting user review |
| `src/neuralflow/workers/stream.py` | Per-worker Valkey stream consumption, fenced outcome persistence, ACK, and pending recovery | Implemented M7 | AI-generated; awaiting user review |
| `src/neuralflow/workers/runner.py` | Worker process command-line entry point | Implemented M7 | AI-generated; awaiting user review |
| `tests/unit/test_job_execution.py` | Handler validation, child-process execution, cancellation, timeout, and error tests | Implemented M7 | AI-generated; awaiting user review |
| `tests/integration/test_worker_execution.py` | PostgreSQL/Valkey worker execution, overlapping child intervals, running cancellation, and recovery tests | Implemented M7; expanded verification | AI-generated; awaiting user review |
| `src/neuralflow/scheduler/policies.py` | Round Robin and Least-Loaded worker selection policies | Implemented M8 | AI-generated; awaiting user review |
| `src/neuralflow/scheduler/service.py` | Priority-aware assignment, stream dispatch, singleton locking, and lease recovery | Implemented M8 | AI-generated; awaiting user review |
| `src/neuralflow/scheduler/runner.py` | Single scheduler command-line entry point | Implemented M8 | AI-generated; awaiting user review |
| `tests/unit/test_scheduler_policies.py` | PostgreSQL-free policy selection tests | Implemented M8 | AI-generated; awaiting user review |
| `tests/integration/test_scheduler.py` | PostgreSQL/Valkey scheduling, durable dispatch, worker termination, lease expiry, locking, and recovery coverage | Implemented M8; expanded verification | AI-generated; awaiting user review |
| `src/neuralflow/ml/runtime_model.py` | Measured per-type bootstrap Random Forest and safe JSON model persistence | Implemented M9 | AI-generated; awaiting user review |
| `src/neuralflow/ml/benchmark.py` | Fixed-seed measured calibration and scheduling-policy replay benchmark | Implemented M9 | AI-generated; awaiting user review |
| `src/neuralflow/ml/work_features.py` | Bounded input-size features for the supported MVP job handlers | Implemented M9 | AI-generated; awaiting user review |
| `tests/unit/test_runtime_model.py` | Runtime model fitting, serialization, and insufficient-data tests | Implemented M9 | AI-generated; awaiting user review |
| `tests/unit/test_ml_scheduler_policy.py` | Earliest-completion choice and Least-Loaded fallback tests | Implemented M9 | AI-generated; awaiting user review |
| `tests/unit/test_benchmark_replay.py` | Fixed-seed trace repeatability and replay metric tests | Implemented M9 | AI-generated; awaiting user review |
| `tests/integration/` | PostgreSQL-backed migration tests | Implemented M2 | AI-generated; awaiting user review |

## Planned application structure

The following paths are planned, not implemented:

```text
src/
└── neuralflow/
    ├── queue/
    └── dashboard/

tests/
├── unit/
└── integration/
