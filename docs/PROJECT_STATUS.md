
# Project Status

Last updated: 2026-12-10

## Current phase

**Phase 1 — Backend foundation**

Status: In progress — M1–M11 implemented and verified.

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

- Added `docs/PROJECT_GUIDE.md`, a code-checked walkthrough of the stack, job lifecycle, scheduling, persistence, configuration, file map, benchmark limits, and learning path.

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

### Milestones

- M2: SQLAlchemy database infrastructure and Alembic migrations — implemented and PostgreSQL-verified.
- M3: Job domain models, bounded validation, and independent state machine — implemented and unit-verified.
- M4: Job persistence, service layer, and initial REST endpoints — implemented and PostgreSQL-verified.
- M5: Integration testing, retries, attempt fencing, and cancellation correctness — implemented and PostgreSQL-verified; HTTP 409 behavior verified through the ASGI app.
- M6: Worker identity, registration, status, heartbeat, and availability — implemented and verified with unit, HTTP, and PostgreSQL tests.
- M7: Per-worker Valkey consumption, bounded child-process execution, durable result/failure reporting, ACK, and pending recovery — implemented and verified with PostgreSQL/Valkey integration tests.
- M8: Single-process scheduler, Round Robin and Least-Loaded selection, priority-ordered dispatch, PostgreSQL advisory locking, and lease recovery — implemented and verified with PostgreSQL/Valkey integration tests.
- M9: Measured-runtime random-forest model, ML earliest-completion selection with Least-Loaded fallback, and fixed-seed benchmark replay — implemented and verified. ML remains opt-in; Least-Loaded remains the runtime default.
- M10: Read-only browser dashboard for job and worker status — implemented and verified; job lists are newest-first and dashboard status counts explicitly cover the displayed latest 100 jobs.
- M11: Persisted, exposed, and displayed ML runtime estimates — implemented and verified.

Broader live-cluster benchmarking remains deferred.

### M2 verification note

The live PostgreSQL migration and readiness checks passed through the integration suite after Docker
daemon access was granted. The initial unprivileged shell could not access the socket; see resolved
CH-005. HTTP route coverage now includes ASGI requests executed outside the restricted sandbox;
CH-006 is resolved.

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

- `.venv/bin/python -m pytest tests/integration -q -rs` outside the restricted sandbox — 17 passed.
- `.venv/bin/python -m pytest -q -rs` outside the restricted sandbox — 78 passed, no skips after M9.
- `.venv/bin/python -m ruff check .` — passed.
- `.venv/bin/python -m ruff format --check .` — passed.
- `.venv/bin/python -m pip check` — passed.
- `.venv/bin/alembic -c alembic.ini upgrade head --sql` — passed.
- `PYTHONPATH=src .venv/bin/python -m neuralflow.workers.runner --help` — passed.
- `PYTHONPATH=src .venv/bin/python -m neuralflow.scheduler.runner --help` — passed.
- `PYTHONPATH=src .venv/bin/python -m neuralflow.ml.benchmark --help` — passed.
- Fixed-seed measured benchmark: 24 calibration executions and 90 trace executions; five replays per policy for each of three workloads. Report: `data/generated/scheduler_benchmark.json` (ignored generated output).
- `git diff --check` — passed.

### M10 — Read-only operations dashboard

- Added a browser dashboard at `http://127.0.0.1:8000/dashboard`, served by the existing FastAPI application.
- Shows status counts for the displayed latest 100 jobs (not global totals), the latest 100 jobs, worker status, and heartbeat-derived availability; refreshes every five seconds and supports manual refresh.
- The dashboard only reads `GET /v1/jobs` and `GET /v1/workers`. It adds no write controls or Python dependencies.
- The initial dashboard showed fields available from the API; M11 below adds persisted runtime estimate reporting.
- Run the API as usual with `PYTHONPATH=src .venv/bin/uvicorn neuralflow.main:app --reload`; open `http://127.0.0.1:8000/dashboard`.
- Verification: `.venv/bin/python -m pytest -q -rs` outside the restricted sandbox — 79 passed, no skips; Ruff lint/format, `pip check`, and `git diff --check` passed.

### M11 — Persisted ML runtime estimates

- Added nullable `jobs.predicted_ms` through Alembic revision `20261210_0003`.
- When a policy can predict runtime, the scheduler stores that estimate atomically with assignment before publishing to Valkey. Round Robin, Least-Loaded, and unsupported model predictions store `null`.
- Retries clear the previous attempt's estimate; completion retains the estimate for the most recently executed attempt.
- Added `predicted_ms` to job API responses and the dashboard's recent-job table. Values are estimates in milliseconds, not actual run durations.
- Earlier M11 verification: 89 tests passed with the singleton-lock test deselected. The unfiltered run occurred while a scheduler was active in another terminal, so the singleton test correctly rejected a second scheduler. The latest full-suite result after the dashboard correction is recorded below.
- Live worker checks: two spawned job child processes had overlapping execution intervals; running cancellation persisted `CANCELLED` and ACKed the stream entry; terminating a worker during a running attempt led to lease expiry, attempt 2 assignment to a replacement worker, and completion.
- Live ML check: benchmark trained a model from 24 measured calibration executions, then the model loaded successfully. ML selected the worker with the lower predicted backlog; a live scheduler assignment persisted `predicted_ms=130.620` ms.
- The small benchmark replay used only three jobs per trace and is a functional check, not evidence of performance improvement.

### Latest verification — dashboard job ordering correction

- `.venv/bin/python -m pytest tests/integration/test_job_persistence.py tests/unit/test_dashboard.py tests/unit/test_job_routes.py -q -rs` — 7 passed.
- `.venv/bin/python -m pytest -q -rs` — 91 passed, no skips.
- `.venv/bin/python -m ruff check .` and `.venv/bin/python -m ruff format --check .` — passed.
- `.venv/bin/python -m pip check` — passed.
- `.venv/bin/alembic -c alembic.ini upgrade head --sql` — passed.
- `git diff --check` — passed.

### M6 — Worker registration and lifecycle

Implemented and verified:
- Stable worker ID registration with duplicate-ID conflict handling.
- Persisted `active`, `draining`, and `offline` status plus server-timestamped heartbeats.
- Availability derived from active status and the configured heartbeat timeout (30 seconds by default).
- `POST /v1/workers`, `GET /v1/workers`, `POST /v1/workers/{worker_id}/heartbeat`, and `PATCH /v1/workers/{worker_id}/status`.
- Alembic migration `20261209_0002` for the worker table.

### M7 — Worker execution

Implemented and verified:
- Fixed handlers for matrix multiplication, prime sieve, and sorting; worker revalidates persisted parameters before execution.
- One spawned child process per job with timeout and cancellation checks.
- Per-worker `worker:{worker_id}` streams and the `neuralflow-workers` consumer group.
- PostgreSQL attempt fencing and result/failure persistence before stream ACK; malformed and stale messages are discarded with ACK.
- Pending-message reclaim after `max(30 seconds, 2 × configured job timeout)`; a reclaimed current attempt can recover after worker failure.
- Live PostgreSQL/Valkey tests cover completion, failure, ACK, pending reclaim, persistence failure recovery, and graceful offline status.
- Run a worker with `PYTHONPATH=src .venv/bin/python -m neuralflow.workers.runner --worker-id <worker-id>`.

### M8 — Scheduler

Implemented and verified:
- Round Robin and Least-Loaded policies select among active workers with fresh heartbeats; load counts assigned and running jobs.
- Queued jobs are scheduled by descending priority and FIFO within a priority.
- Assignment and attempt persistence commit in PostgreSQL before an entry is added to the selected `worker:{worker_id}` stream.
- Expired assigned/running leases are recovered through the fenced job service; attempt 3 expires to terminal `FAILED`.
- The runner holds a PostgreSQL advisory lock for its lifetime so only one scheduler process can run.
- End-to-end PostgreSQL/Valkey coverage verifies scheduler dispatch is consumed by a worker and the result is persisted before ACK.
- The default lease is 180 seconds and is clamped to at least three times the configured job timeout. Override with `NEURALFLOW_SCHEDULER_LEASE_SECONDS`.
- Run with `PYTHONPATH=src .venv/bin/python -m neuralflow.scheduler.runner --policy least-loaded`; use `--policy round-robin` to select Round Robin.
- At M8 completion, ML-assisted earliest-completion scheduling remained deferred pending measured training data.

### M9 — Measured runtime model and benchmark replay

Implemented and verified:
- `src/neuralflow/ml/runtime_model.py`: per-job-type bootstrap random-forest regression trained only on measured child-process runtimes; JSON serialization is data-only and contains no executable pickle.
- `src/neuralflow/ml/benchmark.py`: fixed-seed calibration plus uniform-small, mixed-high-variance, and bursty traces; measures each bounded built-in job in a spawned child, then replays identical measured service times five times against Round Robin, Least-Loaded, and ML-earliest-completion.
- `src/neuralflow/scheduler/policies.py` and `src/neuralflow/scheduler/service.py`: ML earliest-completion sums predicted outstanding work per worker; unsupported or absent model data falls back to Least-Loaded.
- Run the benchmark and train a local model with `PYTHONPATH=src .venv/bin/python -m neuralflow.ml.benchmark`. It writes `data/generated/scheduler_benchmark.json` and `models/runtime_model.json`; both paths are ignored generated artifacts.
- Select the opt-in ML policy with `PYTHONPATH=src .venv/bin/python -m neuralflow.scheduler.runner --policy ml-earliest-completion --model-path models/runtime_model.json`.
- M9 replay result on the recorded WSL2/Python 3.12.3 environment (30 jobs per trace, 3 workers, 5 deterministic replays):

| Workload | Round Robin median makespan | Least-Loaded median makespan | ML median makespan | ML change vs Least-Loaded |
|---|---:|---:|---:|---:|
| Uniform small | 1312.34 ms | 1324.68 ms | 1306.79 ms | -1.35% |
| Mixed high variance | 2234.37 ms | 2234.37 ms | 2234.37 ms | 0.00% |
| Bursty | 2211.34 ms | 2211.34 ms | 2211.34 ms | 0.00% |

These are measured-service-time discrete-event replay results, not live concurrent CPU-cluster results. Child-process startup and IPC are included in measured durations; the replay does not model CPU contention or network worker variation. Treat the observed differences as preliminary; do not claim a general ML performance gain. See [`BENCHMARKS.md`](BENCHMARKS.md) for methodology and full metrics; the root README links the report and architecture diagram.
