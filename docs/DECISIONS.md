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

## D-020 — Persist worker lifecycle in PostgreSQL and derive availability
- Date: 2026-12-09
- Status: ACCEPTED FOR MVP
- Context: The next milestone needs a stable worker identity and a way for the API and future scheduler to distinguish live, draining, and offline workers.
- Decision: Worker IDs are unique strings up to 128 characters. Registration creates an `active` record and duplicate IDs return a conflict. Heartbeat timestamps are server-generated. Status is `active`, `draining`, or `offline`; availability is derived from `active` status and a heartbeat no older than the configured timeout (30 seconds by default).
- Rationale: PostgreSQL remains authoritative, heartbeat freshness is not trusted from worker-supplied timestamps, and availability can be checked without a background process rewriting stale rows.
- Consequences: A stale worker may retain reported status `active` while its derived `available` value is false. A restarted process reuses its existing identity through heartbeat; a worker marked `offline` must heartbeat and explicitly return to `active`.
- Evidence/source: User-approved worker registration/lifecycle milestone.
- Implemented in: `src/neuralflow/workers/`, `src/neuralflow/db/models/workers.py`, and `src/neuralflow/api/routes/workers.py`.

## D-021 — Consume per-worker Valkey streams with durable outcome-before-ACK
- Date: 2026-12-09
- Status: ACCEPTED FOR MVP
- Context: Worker execution must tolerate redelivery and Valkey loss without letting stale attempts overwrite PostgreSQL state.
- Decision: Each worker consumes `worker:{worker_id}` through the `neuralflow-workers` consumer group. Entries contain only `job_id` and `attempt`. The worker verifies assignment ownership, starts the fenced attempt, runs a fixed built-in handler in a spawned child process, persists completion/failure through the job service, then acknowledges the entry. Pending entries are reclaimed after `max(30 seconds, 2 × job timeout)` and may rerun only for the same current worker/attempt.
- Rationale: PostgreSQL remains authoritative; stream ACK follows durable outcome persistence. At-least-once redelivery may repeat deterministic work, while attempt fencing rejects stale state writes.
- Consequences: The scheduler must persist assignment before publishing the matching stream entry. If completion persistence fails, the entry stays pending and may be recomputed after reclaim. No user-supplied code is executed.
- Evidence/source: User-approved worker execution milestone and live Valkey/PostgreSQL integration tests.
- Implemented in: `src/neuralflow/workers/execution.py` and `src/neuralflow/workers/stream.py`.

## D-022 — Run one priority-aware scheduler with fenced leases
- Date: 2026-12-09
- Status: ACCEPTED FOR MVP
- Context: Queued PostgreSQL jobs must be assigned to available workers while the Valkey stream remains disposable and scheduler placement stays authoritative.
- Decision: The single scheduler supports Round Robin and Least-Loaded policies; it orders queued jobs by descending priority and FIFO within equal priority. It commits the job assignment and attempt before `XADD`, uses a PostgreSQL advisory lock to prevent concurrent scheduler processes, and recovers expired assigned/running leases through the existing attempt-fenced transition. Lease duration defaults to 180 seconds and is at least three times the configured job timeout.
- Rationale: PostgreSQL remains authoritative across Valkey failure, one active scheduler avoids competing placement decisions, and stale results remain fenced when a lease is recovered.
- Consequences: A failed/ambiguous `XADD` leaves an assignment to be retried after lease expiry, so dispatch recovery can wait for the lease interval. Delivery and execution remain at-least-once. ML-assisted selection remains deferred until measured data exists.
- Evidence/source: User-approved scheduler milestone and PostgreSQL/Valkey integration tests.
- Implemented in: `src/neuralflow/scheduler/`, `src/neuralflow/jobs/service.py`, and `src/neuralflow/db/repositories/jobs.py`.

## D-023 — Train ML scheduling only from measured runtimes
- Date: 2026-12-10
- Status: ACCEPTED FOR MVP
- Context: ML earliest-completion scheduling needs runtime estimates and must be evaluated against identical workloads without inventing performance results.
- Decision: Use a per-job-type bootstrap Random Forest over log-scaled bounded input features and log measured runtime. Measure calibration jobs by running the fixed built-in handler in a spawned child process. Keep models as validated JSON data. Replay fixed-seed uniform-small, mixed-high-variance, and bursty traces against Round Robin, Least-Loaded, and ML-earliest-completion at least five times using each trace's measured service times. ML remains opt-in and falls back to Least-Loaded when the model is absent or lacks coverage.
- Rationale: This records real execution measurements, keeps model files inspectable and non-executable, and provides identical inputs for policy comparisons without adding an ML dependency.
- Consequences: The current discrete-event replay does not model CPU contention or networked worker differences; measured policy results are preliminary and must not be presented as live-cluster performance claims. Generated model and report files are ignored by Git.
- Evidence/source: User-approved ML/benchmark milestone; 24 measured calibration executions and 90 measured test-trace executions on 2026-12-10; five replays per policy/workload.
- Implemented in: `src/neuralflow/ml/` and `tests/unit/test_runtime_model.py`, `tests/unit/test_benchmark_replay.py`.

## D-024 — Serve a read-only dashboard from the API
- Date: 2026-12-10
- Status: ACCEPTED FOR MVP
- Context: Operators need a view of job progress and worker availability without introducing another service or changing backend state.
- Decision: Serve a browser page from FastAPI. It polls only the existing job-list and worker-list endpoints and provides no write controls.
- Rationale: Reuses the existing API and avoids a new runtime dependency or separately managed dashboard process.
- Consequences: The page initially showed fields available from the API. M11 subsequently added a persisted runtime estimate and exposed it as optional data.
- Evidence/source: User-approved M10 dashboard milestone.
- Implemented in: `src/neuralflow/api/routes/dashboard.py`, `src/neuralflow/api/routes/dashboard.html`, and `tests/unit/test_dashboard.py`.

## D-025 — Persist model runtime estimates with the assigned attempt
- Date: 2026-12-10
- Status: ACCEPTED FOR MVP
- Context: Operators need to see the runtime estimate used by ML scheduling, tied to the attempt it informed.
- Decision: Store nullable `jobs.predicted_ms` as a positive finite duration in milliseconds. The scheduler writes it in the same PostgreSQL CAS transaction as assignment, before Valkey publication. Non-ML policies and unsupported predictions leave it null. Clear it when an attempt retries; retain it after completion for the latest attempt.
- Rationale: PostgreSQL remains authoritative, and the estimate can be inspected alongside attempt number and worker assignment.
- Consequences: The estimate reflects the model's measured isolated child-process runtime, not a guaranteed duration under worker contention. It is not actual runtime telemetry.
- Evidence/source: User-approved continuation after M10; assignment and persistence tests.
- Implemented in: `src/neuralflow/jobs/`, `src/neuralflow/db/`, `src/neuralflow/scheduler/`, and the job API/dashboard.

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
