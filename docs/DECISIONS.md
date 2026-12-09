# NeuralFlow — Technical Decision Log

Statuses: PROPOSED, ACCEPTED, SUPERSEDED, REJECTED.

## D-001 — PostgreSQL is the source of truth
- Date: 2026-12-09
- Status: ACCEPTED FOR MVP
- Context: Work must be recoverable if the broker restarts or is cleared.
- Decision: PostgreSQL stores authoritative job state; Valkey handles dispatch/queueing and heartbeat data.
- Consequence: Recovery/reaper logic is required; avoid dual-writing job creation to both systems.
- Source: User-supplied NeuralFlow architecture PDF.

## D-002 — Per-worker queues
- Date: 2026-12-09
- Status: ACCEPTED FOR MVP
- Context: Scheduling policies need control over worker placement.
- Decision: Use one Valkey stream per worker, not one shared pull queue.
- Consequence: Scheduler controls placement and worker streams must be managed.
- Source: User-supplied PDF.

## D-003 — One scheduler process in MVP
- Date: 2026-12-09
- Status: ACCEPTED FOR MVP
- Decision: Run one scheduler. If two are ever run, use a PostgreSQL advisory lock to keep one active.
- Consequence: Scheduler is a known single point of failure in MVP.
- Source: User-supplied PDF.

## D-004 — Processes, not threads, for job execution
- Date: 2026-12-09
- Status: ACCEPTED FOR MVP
- Decision: Each worker launches a child process per job to support CPU execution, timeout, and cancellation.
- Consequence: Process lifecycle, IPC, resource limits, and cleanup require care.
- Source: User-supplied PDF.

## D-005 — At-least-once delivery with attempt fencing
- Date: 2026-12-09
- Status: ACCEPTED FOR MVP
- Decision: Design for at-least-once delivery; use attempt numbers and compare-and-set updates to reject stale results.
- Consequence: Handlers should be safe to rerun; do not claim exactly-once execution.
- Source: User-supplied PDF.

## D-006 — Compare three scheduling policies
- Date: 2026-12-09
- Status: ACCEPTED FOR MVP
- Decision: Round Robin, Least-Loaded, ML-assisted earliest completion.
- Consequence: Replay identical seeded traces; Least-Loaded is the meaningful baseline ML should attempt to beat.
- Source: User-supplied PDF.

## D-007 — Use WSL2 and Ubuntu for development
- Date: 2026-12-09
- Status: ACCEPTED
- Context: Develop and run the Linux-oriented Python and Docker stack on a Windows laptop.
- Decision: Use WSL2 with Ubuntu 24.04.5 LTS as the primary development environment.
- Rationale: Provides a Linux development environment while retaining Windows and VS Code integration.
- Consequences: Project files and virtual environment live inside the WSL Linux filesystem.
- Evidence/source: Environment setup and successful tool verification.
- Implemented in: Development environment, outside repository.

## D-008 — Run Docker Engine inside WSL
- Date: 2026-12-09
- Status: ACCEPTED
- Context: Run local infrastructure without depending on a separate cloud service.
- Decision: Install Docker Engine and Docker Compose directly inside Ubuntu under WSL2.
- Rationale: Keeps the development and container workflows within the same Linux environment.
- Consequences: Docker daemon and containers are managed from WSL.
- Evidence/source: Docker hello-world test and successful Compose startup.
- Implemented in: Local WSL environment.

## D-009 — Bind infrastructure ports to localhost
- Date: 2026-12-09
- Status: ACCEPTED
- Context: PostgreSQL and Valkey are development dependencies and do not need network exposure.
- Decision: Publish ports on 127.0.0.1 only.
- Rationale: Restricts access to local development clients.
- Consequences: Other devices on the local network cannot directly connect through these published ports.
- Evidence/source: `compose.yaml`.
- Implemented in: `compose.yaml`.

## D-010 — Persist PostgreSQL data; keep Valkey disposable
- Date: 2026-12-09
- Status: ACCEPTED FOR MVP
- Context: PostgreSQL is authoritative while Valkey is a recoverable dispatch layer.
- Decision: Use a named Docker volume for PostgreSQL and disable Valkey persistence in the initial setup.
- Rationale: Preserve authoritative records while allowing queue state to be reconstructed.
- Consequences: Recovery logic must handle loss of Valkey data. Removing the PostgreSQL volume would destroy local database data.
- Evidence/source: Project architecture and `compose.yaml`.
- Implemented in: `compose.yaml`.

## D-011 — Use Python 3.12
- Date: 2026-12-09
- Status: ACCEPTED
- Context: Establish a consistent Python runtime for development.
- Decision: Target Python 3.12 and configure Ruff accordingly.
- Rationale: Matches the installed Python 3.12.3 environment.
- Consequences: Development and testing should use Python 3.12 unless a later decision changes the target.
- Evidence/source: Python version verification and `pyproject.toml`.
- Implemented in: `pyproject.toml` and local virtual environment.

## D-012 — Use requirements.txt and pyproject.toml for Python tooling
- Date: 2026-12-09
- Status: ACCEPTED
- Context: Dependencies, tests and linting need consistent project-level configuration.
- Decision: Declare dependency compatibility ranges in `requirements.txt`; configure pytest and Ruff in `pyproject.toml`.
- Rationale: Keep initial setup straightforward and avoid introducing a more complex dependency manager before implementation.
- Consequences: `requirements.txt` currently uses version ranges, not a fully pinned lock file. Reproducible dependency locking remains future work.
- Evidence/source: Successful dependency installation, `pip check`, Ruff and formatting checks.
- Implemented in: `requirements.txt`, `pyproject.toml`.

## D-013 — Separate liveness and readiness endpoints
- Date: 2026-12-09
- Status: ACCEPTED FOR MVP
- Context: Process health and dependency availability have different meanings for service checks.
- Decision: `GET /healthz` reports only that the FastAPI process is serving requests. `GET /readyz` reports whether required dependencies are available.
- Rationale: A database outage should not make process liveness ambiguous, while readiness must prevent traffic from being treated as serviceable before dependencies are available.
- Consequences: Readiness checks require dependency-specific infrastructure code; M1 provides the boundary and M2 connects PostgreSQL.
- Implemented in: `src/neuralflow/api/routes/health.py`.

## D-014 — Keep domain logic independent of infrastructure
- Date: 2026-12-09
- Status: ACCEPTED FOR MVP
- Context: State transitions and input rules must be testable without a running database or HTTP application.
- Decision: Job domain models, validation, and the state machine must not import FastAPI, SQLAlchemy, Alembic, Valkey, or infrastructure clients.
- Rationale: Keeps failure-sensitive rules straightforward and enables fast PostgreSQL-free unit tests.
- Consequences: API and persistence layers translate into and out of domain objects; integration tests cover transaction behavior separately.
- Implemented in: M1 package boundary; domain implementation planned for M3.

## D-015 — Use Alembic for schema evolution
- Date: 2026-12-09
- Status: ACCEPTED FOR MVP
- Context: PostgreSQL schema changes must be repeatable and reviewable across fresh clones and test environments.
- Decision: Use Alembic revisions for all schema changes; do not create application tables with `Base.metadata.create_all()` during startup.
- Rationale: Versioned forward migrations make schema state explicit and allow integration tests to build a fresh database consistently.
- Consequences: New ORM models require corresponding migration revisions; live migration verification requires PostgreSQL.
- Implemented in: `alembic.ini`, `alembic/env.py`, and `alembic/versions/20261209_0001_initial.py`.

## D-016 — Establish hard MVP job input bounds
- Date: 2026-12-09
- Status: ACCEPTED FOR MVP
- Context: CPU-bound jobs must have predictable resource requirements and must not accept unbounded input.
- Decision: Limit matrix dimensions to 64 per dimension, prime sieve limits to 1,000,000, sorting inputs to 100,000 values, and priorities to -10 through 10. Reject non-finite numeric values and extra request fields.
- Rationale: These conservative local-development bounds protect the MVP process while retaining useful workloads; they can be revised only with measured evidence and a documented decision.
- Consequences: Larger workloads require an explicit scope/decision change; validation remains independent of execution and persistence.
- Implemented in: `src/neuralflow/jobs/validation.py`.

## D-017 — Keep API, service, repository, and domain responsibilities separate
- Date: 2026-12-09
- Status: ACCEPTED FOR MVP
- Context: Job endpoints need persistence without coupling HTTP handlers to SQLAlchemy or state-transition details.
- Decision: API routes handle HTTP translation, the job service coordinates use cases, repositories handle SQLAlchemy persistence, and the domain state machine owns lifecycle rules.
- Rationale: This is the smallest modular boundary that supports PostgreSQL-free service/domain tests and later scheduler/worker integration.
- Consequences: Each layer performs explicit translation; no generic repository or framework abstraction is introduced.
- Implemented in: `src/neuralflow/api/routes/jobs.py`, `src/neuralflow/jobs/service.py`, and `src/neuralflow/db/repositories/jobs.py`.

## D-018 — Enforce state transitions with database compare-and-set
- Date: 2026-12-09
- Status: ACCEPTED FOR MVP
- Context: At-least-once delivery and concurrent actors can produce stale results or cancellation writes.
- Decision: Persist lifecycle transitions only when both the stored status and attempt number match the state read by the service.
- Rationale: This provides attempt-number fencing and prevents stale workers or concurrent requests from overwriting newer authoritative state.
- Consequences: A failed compare-and-set raises a conflict and callers must reread current PostgreSQL state; transitions are not silently retried.
- Implemented in: `src/neuralflow/db/repositories/jobs.py` and `src/neuralflow/jobs/service.py`.

## D-019 — Retain worker identity when cancelling active work
- Date: 2026-12-09
- Status: ACCEPTED FOR MVP
- Context: A cancelled assigned/running job may still have an executor that needs to receive or observe cancellation.
- Decision: Keep the current `worker_id` on a cancelled active job for identification; clear its lease and close the persisted attempt with outcome `cancelled`. Cancelling a queued job creates no attempt record.
- Rationale: The worker association identifies the executor involved in the active attempt and can support later cancellation signaling and audit.
- Consequences: Cancellation alone does not prove the worker process has stopped; execution remains at-least-once and needs worker-side cancellation handling when that phase is implemented.
- Evidence/source: M5 handoff semantics review.
- Implemented in: `src/neuralflow/jobs/state_machine.py` and `src/neuralflow/db/repositories/jobs.py`.

## Decision template
```text
## D-XXX — Title
- Date:
- Status:
- Context/problem:
- Options considered:
- Decision:
- Rationale:
- Consequences/trade-offs:
- Evidence/source:
- Implemented in:
```
