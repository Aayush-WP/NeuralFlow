# NeuralFlow — Changelog

Newest entries first. Record meaningful code, configuration, and architecture changes.

## [Unreleased]

### 2026-12-10 — Start-to-finish project guide

- Added a detailed guide covering the system flow, technology choices, persistence and recovery semantics, scheduler policies, setup, configuration, code map, benchmark interpretation, and project limits.
- Linked the guide from the README and documentation index.
- Implemented by: AI-GENERATED (Codex, GPT-6); awaiting user review.

### 2026-12-10 — Public README, architecture figure, and benchmark report

- Added a root README with project scope, architecture, fresh-clone setup, API example, worker/scheduler startup, and ML benchmark instructions.
- Added an SVG system diagram and documented the measured benchmark methodology, all policy metrics, and the replay's limitations.
- Embedded the genuine dashboard screenshot supplied by the user at `docs/assets/dashboard.png`.
- Verification: documentation links and command examples reviewed against repository configuration and entry points; no application code changed.
- Implemented by: AI-GENERATED (Codex, GPT-6); awaiting user review.

### 2026-12-10 — Dashboard job ordering correction

- Job list API now orders by `created_at DESC, id DESC`, so the dashboard receives the newest 100 jobs in deterministic newest-first order.
- The dashboard states that job status cards count only those displayed jobs. Added PostgreSQL regression coverage with 105 jobs, including timestamp ties.
- Verification: targeted regression/API tests — 7 passed; full suite — 91 passed; Ruff, `pip check`, Alembic offline SQL, and `git diff --check` passed.
- Implemented by: AI-GENERATED (Codex, GPT-6); awaiting user review.

### 2026-12-10 — M11 persisted ML runtime estimates

- Added Alembic revision `20261210_0003` and nullable `jobs.predicted_ms`; scheduler writes supported model estimates atomically with assignment before Valkey publication.
- Retry clears the prior attempt estimate. Job API responses and the dashboard show the optional value in milliseconds.
- Non-ML policies and unsupported model predictions produce null. The estimate is not actual handler runtime.
- Verification at M11: 89 tests passed with the singleton-lock test deselected. The unfiltered run occurred while the user had a scheduler running in another terminal, so its singleton-lock rejection was expected. Subsequent full-suite results are recorded in the dashboard ordering correction below. Live checks confirmed concurrent child execution, running cancellation, worker termination recovery/retry, and ML estimate persistence.
- Implemented by: AI-GENERATED (Codex, GPT-6); awaiting user review.

### 2026-12-10 — M10 read-only operations dashboard

- Added `/dashboard` to FastAPI. It shows job-state counts, the latest 100 jobs, worker status, and heartbeat-derived availability, refreshing every five seconds.
- It uses existing read endpoints, has no write controls, and adds no Python dependency. M11 subsequently added optional persisted scheduler predictions to the job API and dashboard.
- Added an ASGI test for dashboard serving and expected API data sources.
- Implemented by: AI-GENERATED (Codex, GPT-6); awaiting user review.

### 2026-12-10 — M9 measured-runtime ML scheduling and policy replay

- Added a pure-Python bootstrap Random Forest trained from measured child-process runtimes and safely serialized as JSON; absent/unsupported predictions fall back to Least-Loaded.
- Added fixed-seed uniform-small, mixed-high-variance, and bursty workload traces, measured each job once, and replayed identical measured service times five times per policy.
- Recorded 24 calibration executions (8 per job type) and 90 workload executions on WSL2/Python 3.12.3. ML median makespan changed -1.35% on uniform-small and 0.00% on the other two traces versus Least-Loaded.
- These are preliminary discrete-event replay results; the simulator excludes concurrent CPU contention and network-worker variation.
- Verification: full suite passed, 78 tests with no skips; final quality checks are in the session log. Generated report/model artifacts remain ignored.
- Implemented by: AI-GENERATED (Codex, GPT-6); awaiting user review.

### 2026-12-09 — M8 scheduler

- Added deterministic Round Robin and Least-Loaded worker selection, with FIFO ordering within descending job priority.
- Added PostgreSQL assignment and attempt persistence before per-worker Valkey stream publication, plus fenced recovery of expired assigned/running leases.
- Added a PostgreSQL advisory lock to enforce the single-scheduler MVP and a CLI with selectable policy.
- Added policy unit tests and PostgreSQL/Valkey integration coverage for durable dispatch, lease recovery, and Valkey outage handling.
- Verification: 69 tests passed with no skips, including full scheduler-to-worker handoff; final quality checks are recorded in the session log.
- Implemented by: AI-GENERATED (Codex, GPT-6); awaiting user review. ML-assisted policy remains deferred.

### 2026-12-09 — M7 worker execution

- Added fixed matrix multiplication, prime sieve, and sorting handlers with parameter revalidation in spawned child processes.
- Added per-worker Valkey stream consumption, attempt-fenced PostgreSQL outcome persistence before ACK, pending-entry reclaim, heartbeat, and graceful offline handling.
- Added a worker CLI and PostgreSQL/Valkey integration coverage for completion, failure, ACK, recovery, and shutdown.
- Verification: full suite passed with 60 tests and no skips; final quality checks are recorded in the session log.
- Implemented by: AI-GENERATED (Codex, GPT-6); awaiting user review.

### 2026-12-09 — M6 worker registration and lifecycle

- Added persisted worker identity, lifecycle status, server-timestamped heartbeat, and derived availability.
- Added worker registration, listing, heartbeat, and status endpoints with bounded IDs and conflict/not-found mappings.
- Added Alembic migration `20261209_0002_workers` and configurable heartbeat timeout (30 seconds by default).
- Verification: full suite passed, 50 tests; 8 PostgreSQL integration tests passed. Scheduler and worker execution were not included in this milestone.
- Implemented by: AI-GENERATED (Codex, GPT-6); awaiting user review.

### 2026-12-09 — M5 review corrections

- Enforced the three-attempt assignment limit and cleared stale result/error/lease data on retry.
- Persisted attempt lifecycle records and job result/error/lease data atomically with compare-and-set transitions, with rollback on persistence exceptions.
- Added successful-completion, lease-expiry, and commit-failure rollback PostgreSQL integration coverage; all 7 integration tests now pass.
- Added Starlette `httpx2` test dependency and ASGI-level health, readiness, and HTTP 409 coverage; confirmed the prior hang was restricted to sandbox execution.
- Recorded active cancellation worker-ID retention in D-019.
- Implemented by: AI-GENERATED (Codex, GPT-6); awaiting user review.
- Verification: full suite outside the restricted sandbox: 44 passed with no skips; Ruff, formatting, pip check, offline Alembic SQL, and diff checks passed.

### 2026-12-09 — Phase 1 M5 transition correctness

- Added database compare-and-set updates guarded by current status and attempt.
- Added service operations for fenced assignment, start, completion, failure, lease expiry, and cancellation.
- Added integration tests for retry exhaustion, stale attempts, and concurrent stale writes.
- Added unit tests for simulated compare-and-set conflicts and service fencing.
- Implemented by: AI-GENERATED (Codex, GPT-5); awaiting user review.
- Verification: 33 unit tests passed; 4 PostgreSQL integration tests skipped when the service is unavailable; quality checks passed.

### 2026-12-09 — Phase 1 M4 persistence and job API

- Added SQLAlchemy `jobs` and `job_attempts` persistence models and repository operations.
- Expanded the Alembic baseline to create the job persistence schema.
- Added a job service coordinating domain operations and persistence.
- Added initial job endpoints for create, get, list, and cancel.
- Added PostgreSQL-free service and route tests.
- Implemented by: AI-GENERATED (Codex, GPT-5); awaiting user review.
- Verification: 31 unit tests passed; 2 PostgreSQL integration tests are skipped when the service is unavailable; Ruff, formatting, pip check, and migration SQL generation passed.

### 2026-12-09 — Phase 1 M3 job domain and state machine

- Added independent job types, statuses, attempt outcomes, and domain models.
- Added bounded discriminated Pydantic validation for matrix multiplication, prime sieve, and sorting.
- Added pure state transitions for assignment, execution, completion, retries, lease expiry, cancellation, and attempt fencing.
- Added PostgreSQL-free unit tests for validation and lifecycle correctness.
- Implemented by: AI-GENERATED (Codex, GPT-5); awaiting user review.
- Verification: 14 focused M3 tests passed; Ruff checks passed.

### 2026-12-09 — Phase 1 M2 database foundation

- Added Alembic as a migration dependency and configured a versioned migration environment.
- Added SQLAlchemy engine, session, metadata, and PostgreSQL readiness infrastructure.
- Added an initial empty migration baseline; application tables remain deferred to M3/M4.
- Added unit tests for database configuration and an integration migration test using PostgreSQL.
- Implemented by: AI-GENERATED (Codex, GPT-5); awaiting user review.
- Verification: unit tests, Ruff, formatting, pip check, and Alembic offline SQL generation passed; live PostgreSQL verification pending because Docker was unavailable.

### 2026-12-09 — Phase 1 M1 backend skeleton

- Added the `src/neuralflow/` package and FastAPI application factory.
- Added typed environment-backed application settings.
- Added separate `/healthz` and `/readyz` endpoints.
- Added PostgreSQL-free unit tests for configuration, application creation, and health semantics.
- Updated project records for M1 implementation status and architecture boundaries.
- Implemented by: AI-GENERATED (Codex, GPT-5); awaiting user review.
- Verification: 4 unit tests passed; Ruff lint and format checks passed.

### Added
- Initial project documentation kit.
- Initial proposed architecture and phase tracking.
- WSL2 Ubuntu development environment setup.
- Python virtual environment and dependency configuration.
- Docker Compose configuration for PostgreSQL 17 and Valkey 8.
- Environment variable templates and local configuration.
- Pytest and Ruff project configuration.

### Changed
- Updated repository file structure documentation to reflect actual files.
- Updated project status to reflect Phase 0 completion.

### Fixed
- None.

### Removed
- None.

## 2026-12-09 — Phase 0 environment and infrastructure setup

- Change:
  - Installed and configured Ubuntu 24.04.5 under WSL2.
  - Installed Git, Python development tools, Docker Engine and Docker Compose.
  - Created `.venv` and installed dependencies from `requirements.txt`.
  - Added `compose.yaml` with PostgreSQL 17 and Valkey 8.
  - Added `.env.example` and local `.env` configuration.
  - Added `pyproject.toml` with pytest and Ruff settings.
  - Updated project status and repository structure documentation.
- Reason:
  - Establish a reproducible local development environment before application implementation.
- Files:
  - `.gitignore`
  - `.env.example`
  - `compose.yaml`
  - `requirements.txt`
  - `pyproject.toml`
  - `docs/PROJECT_STATUS.md`
  - `docs/FILE_STRUCTURE.md`
- Implemented by: Joint (AI-assisted guidance; user executed setup and created configuration files).
- Reviewed by: User.
- Verification:
  - Docker containers report healthy.
  - PostgreSQL accepts connections and Python executes `SELECT 1`.
  - Valkey responds to `PING` through CLI and Python client.
  - `pip check` passes.
  - `ruff check .` passes.
  - `ruff format --check .` passes.
  - `.env` and `.venv/` are Git-ignored.
- Commit/PR: `e1f1446`.

## Entry template

```text
## YYYY-MM-DD — Short change title
- Change:
- Reason:
- Files:
- Implemented by: User / ChatGPT / [agent name] / Joint
- Reviewed by:
- Verification:
- Commit/PR:
```

This summarizes meaningful changes; Git history remains the detailed source of code changes.
