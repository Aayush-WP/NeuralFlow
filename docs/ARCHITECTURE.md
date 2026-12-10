# NeuralFlow — Architecture

Status: M1–M11 implemented and verified.

## System overview

The README embeds the rendered [architecture diagram](assets/architecture.svg).

```text
Client / Browser dashboard
       | HTTP /v1
       v
    FastAPI --------------------> PostgreSQL
       |                           source of truth:
       |                           jobs, attempts, workers,
       |                           model versions
       v
 Scheduler (single process)
   - polls QUEUED jobs
   - applies scheduling policy
   - marks ASSIGNED in DB
   - dispatches to selected worker stream
   - reaper recovers expired leases
       |
       v
     Valkey
       |-------------------|-------------------|
       v                   v                   v
  worker:w1            worker:w2            worker:w3
       |                   |                   |
    Worker 1            Worker 2            Worker 3
       +---- one child process per job -------+
             timeout / cancellation

Measured calibration jobs -> Random Forest JSON model
Scheduler loads an opt-in model; falls back to Least-Loaded if absent.
```

## Components
- **FastAPI:** validates requests and exposes job/worker endpoints.
- **PostgreSQL:** authoritative job state, attempts, worker records, model versions.
- **Valkey:** per-worker streams and heartbeat keys with TTL; recoverable/disposable.
- **Scheduler:** single active process; polls jobs, selects worker, dispatches, reaps expired leases.
- **Workers:** three processes; each job runs in a child process for timeout/cancellation.
- **ML trainer/inference:** measured bounded job executions train per-type Random Forests to predict log runtime; unsupported or missing predictions fall back to Least-Loaded.
- **Browser dashboard:** read-only job and worker overview served by FastAPI and refreshed from existing API endpoints.

## Scheduling policies
1. Round Robin: cycle through workers.
2. Least-Loaded: worker with fewest ASSIGNED plus RUNNING jobs.
3. ML-assisted earliest completion: predicted backlog runtime plus predicted new-job runtime; choose minimum.

Policy interface concept: `pick_worker(job, cluster_state) -> worker_id`.

## Job state machine
```text
QUEUED -> ASSIGNED -> RUNNING -> COMPLETED
   ^          |           |
   |          |           +----> FAILED (after max attempts)
   |          |
   +----------+ lease expiry / worker death: attempt + 1

Any non-terminal state -> CANCELLED
```

Retries return to QUEUED with an incremented attempt. Maximum attempts: 3. Use compare-and-set state transitions and attempt-number fencing to reject stale results.

## Failure handling
- Worker dies: heartbeat TTL/lease expiry; reaper requeues.
- Scheduler crashes after DB assignment but before dispatch: lease expires; reaper requeues.
- Zombie worker returns late: reject stale attempt result.
- Repeated failure: FAILED after maximum attempts.
- Timeout: terminate child process and fail/retry according to policy.
- Valkey restart/flush: recover stale work from PostgreSQL.
- Queue depth over limit: reject submissions with overload response.

Delivery is at-least-once, not exactly-once. Handlers should be safe to rerun.

## Benchmark design
Use fixed-seed traces: uniform small jobs, mixed high-variance jobs, bursty arrivals. Replay identical traces against each scheduler at least five times. Measure makespan, mean/p95 wait, throughput, worker utilization, scheduler decision overhead. Report losses as well as wins.

The measured M9 methodology, complete recorded results, and limitations are documented in
[`BENCHMARKS.md`](BENCHMARKS.md).

## Planned API
- `POST /v1/jobs`
- `GET /v1/jobs/{id}`
- `GET /v1/jobs?status=&limit=`
- `POST /v1/jobs/{id}/cancel`
- `POST /v1/workers` — register a unique worker ID.
- `GET /v1/workers`
- `POST /v1/workers/{worker_id}/heartbeat`
- `PATCH /v1/workers/{worker_id}/status`
- `GET /healthz`
- `GET /readyz`

Use UUID IDs, explicit units in fields, discriminated job-type validation, and hard parameter bounds.

`/healthz` reports process liveness without checking dependencies. `/readyz` reports
dependency readiness by running `SELECT 1` against PostgreSQL.
Worker availability is true only when reported status is `active` and the server-recorded heartbeat
is no older than the configured timeout (30 seconds by default). `draining`, `offline`, and stale
workers are unavailable. No background task rewrites stale status records.

## Module boundaries

The job domain and state machine are independent of FastAPI, SQLAlchemy, Alembic, Valkey,
and infrastructure clients. API routes call application services; services coordinate domain
logic and repositories; repositories handle persistence. The M1 application factory does not
connect to external services during import or startup.

## Tables
- `jobs`: id, job_type, params, priority, status, attempt, worker_id, lease_expires_at, predicted_ms, result, error, timestamps. `predicted_ms` stores the ML runtime estimate for the latest assigned attempt; it is null when unavailable.
- `job_attempts`: job_id, attempt, worker_id, started_at, finished_at, outcome.
- `workers`: id, status, last_heartbeat.
- `model_versions`: id, trained_at, metrics, file_path.

## Implementation status

M1 implemented and verified:
- `src/neuralflow/config.py`: typed settings.
- `src/neuralflow/api/app.py`: FastAPI application factory.
- `src/neuralflow/api/routes/health.py`: liveness and readiness endpoints.
- `tests/unit/`: PostgreSQL-free configuration, factory, and health tests.

M2 implemented:
- `src/neuralflow/db/`: SQLAlchemy engine, session, metadata, and PostgreSQL readiness infrastructure.
- `alembic.ini`, `alembic/env.py`, and `alembic/versions/`: migration configuration and initial baseline.
- `tests/integration/`: PostgreSQL migration test, skipped when the service is unavailable.

Live PostgreSQL migration and readiness verification passed; CH-005 is resolved.

M3 implemented and unit-verified:
- `src/neuralflow/jobs/types.py`: job types, statuses, and attempt outcomes.
- `src/neuralflow/jobs/models.py`: infrastructure-independent job and attempt models.
- `src/neuralflow/jobs/validation.py`: bounded discriminated Pydantic submission models.
- `src/neuralflow/jobs/state_machine.py`: pure lifecycle transitions, retries, cancellation, and fencing.
- `tests/unit/test_job_validation.py` and `tests/unit/test_state_machine.py`: PostgreSQL-free domain tests.

M4 implemented:
- `src/neuralflow/db/models/`: authoritative `jobs` and `job_attempts` persistence models.
- `src/neuralflow/db/repositories/`: SQLAlchemy job repository.
- `src/neuralflow/jobs/service.py`: application service coordinating domain operations and persistence.
- `src/neuralflow/api/routes/jobs.py`: initial job REST endpoints.
- `src/neuralflow/api/schemas/jobs.py`: HTTP response schema.
- `tests/unit/test_job_service.py` and `tests/unit/test_job_routes.py`: PostgreSQL-free service and route tests.
- `tests/integration/test_job_persistence.py`: real PostgreSQL persistence flow test.

M5 implemented:
- `src/neuralflow/db/repositories/jobs.py`: compare-and-set persistence guarded by status and attempt.
- `src/neuralflow/jobs/service.py`: fenced assignment, start, completion, failure, lease-expiry, and cancellation operations; result, error, and lease values pass through the service.
- Assignment and attempt lifecycle persistence are written in the same transaction as the job CAS. Failed writes roll back the session. PostgreSQL integration verification passed.
- Active cancellation retains worker identity and closes the attempt as cancelled; queued cancellation has no attempt row (D-019).
- `tests/integration/test_state_transitions.py`: retry exhaustion and stale-attempt integration coverage.
- `tests/integration/test_compare_and_set.py`: concurrent stale-write rejection coverage.
- `src/neuralflow/workers/`: infrastructure-independent worker model, status, and lifecycle service.
- `src/neuralflow/db/models/workers.py` and `src/neuralflow/db/repositories/workers.py`: worker persistence.
- `src/neuralflow/api/routes/workers.py` and `src/neuralflow/api/schemas/workers.py`: registration, status, heartbeat, and availability API.
- `alembic/versions/20261209_0002_workers.py`: worker table migration.
- Worker lifecycle unit, ASGI HTTP, and PostgreSQL integration coverage passes.

Live PostgreSQL persistence and transition integration verification passed under CH-005. HTTP
health/readiness and cancellation conflict responses were verified through ASGI transport; CH-006
is resolved.

M6 worker registration and lifecycle implemented and verified:
- Worker identities and active/draining/offline state are persisted in PostgreSQL; availability is derived from status and heartbeat freshness.
- Worker register/list, heartbeat, and status API routes are available; see D-020.

M7 worker execution implemented and verified:
- `src/neuralflow/workers/execution.py`: fixed MVP handlers execute in spawned child processes with timeout and cancellation checks.
- `src/neuralflow/workers/stream.py`: consumes `worker:{worker_id}` via `neuralflow-workers`; persists fenced results/failures before ACK and reclaims pending entries. See D-021.
- `src/neuralflow/workers/runner.py`: CLI entry point; run with `PYTHONPATH=src .venv/bin/python -m neuralflow.workers.runner --worker-id <worker-id>`.
- PostgreSQL/Valkey integration coverage exercises completion, failure, pending recovery, and graceful shutdown.

M8 scheduler implemented and verified:
- `src/neuralflow/scheduler/policies.py`: deterministic Round Robin and Least-Loaded policies over available worker IDs; ties resolve by worker ID.
- `src/neuralflow/scheduler/service.py`: priority/FIFO queue selection, fenced lease recovery, PostgreSQL assignment before Valkey `XADD`, and PostgreSQL advisory singleton lock.
- `src/neuralflow/scheduler/runner.py`: single scheduler CLI with `--policy least-loaded` (default) or `--policy round-robin`.
- Lease length defaults to 180 seconds and is clamped to at least three times the worker job timeout. Configure with `NEURALFLOW_SCHEDULER_LEASE_SECONDS`.
- Live PostgreSQL/Valkey coverage verifies policy dispatch, assignment persistence before publication, assignment and running lease recovery, and dispatch outage recovery.

M9 measured-runtime model and scheduler replay implemented and verified:
- `src/neuralflow/ml/runtime_model.py`: pure-Python bootstrap random-forest regression, trained from measured per-job child-process durations and saved as validated JSON data.
- `src/neuralflow/ml/benchmark.py`: generates deterministic calibration and three seeded test traces, measures each built-in job once in a spawned child, and replays the same measured service times at least five times against each policy.
- `src/neuralflow/scheduler/policies.py`: ML earliest-completion sums predicted outstanding runtimes for each worker; an absent or unsupported model falls back to Least-Loaded.
- Runtime selection is opt-in with `--policy ml-earliest-completion`; Least-Loaded remains the default.
- The recorded 30-job-per-workload replay measured ML makespan change of -1.35% on uniform-small and 0.00% on mixed-high-variance and bursty workloads versus Least-Loaded. These are preliminary discrete-event results from isolated measured runtimes; CPU contention and networked workers are not modeled. See `docs/PROJECT_STATUS.md` and the ignored generated report.

M10 read-only operations dashboard:
- `src/neuralflow/api/routes/dashboard.py` and `dashboard.html`: serve `/dashboard` from the FastAPI process without another runtime dependency.
- The page polls `GET /v1/jobs?limit=100` and `GET /v1/workers`, showing job-state counts, recent jobs, worker status, and heartbeat-derived availability.
- The dashboard performs no writes. M10 initially had no persisted estimate field; M11 adds estimate reporting below.
- Run the API with `PYTHONPATH=src .venv/bin/uvicorn neuralflow.main:app --reload` and open `http://127.0.0.1:8000/dashboard`.

M11 persisted runtime estimates:
- `alembic/versions/20261210_0003_predicted_runtime.py` adds nullable `jobs.predicted_ms`.
- The ML policy exposes the predicted duration for an assigned job; the scheduler commits it with the assignment before publishing to Valkey. Non-ML policies and unsupported predictions store null.
- Retry transitions clear the previous estimate. Completion retains the latest attempt estimate. The job API and dashboard show the estimate in milliseconds; actual handler runtime is not represented by this field.
