# NeuralFlow — Changelog

Newest entries first. Record meaningful code, configuration, and architecture changes.

## [Unreleased]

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
