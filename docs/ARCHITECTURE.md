# NeuralFlow — Architecture

Status: M1–M5 implemented; PostgreSQL integration verification for M2, M4, and M5 passed; remaining components are proposed design.

## System overview

```text
Client / Streamlit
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

Trainer (offline CLI): PostgreSQL history -> Random Forest -> model file
Scheduler loads model; falls back to Least-Loaded if absent.
```

## Components
- **FastAPI:** validates requests and exposes job/worker endpoints.
- **PostgreSQL:** authoritative job state, attempts, worker records, model versions.
- **Valkey:** per-worker streams and heartbeat keys with TTL; recoverable/disposable.
- **Scheduler:** single active process; polls jobs, selects worker, dispatches, reaps expired leases.
- **Workers:** three processes; each job runs in a child process for timeout/cancellation.
- **ML trainer/inference:** offline training from measured history; Random Forest predicts log runtime.
- **Streamlit:** one-page queue/worker/prediction dashboard.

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

## Planned API
- `POST /v1/jobs`
- `GET /v1/jobs/{id}`
- `GET /v1/jobs?status=&limit=`
- `POST /v1/jobs/{id}/cancel`
- `GET /v1/workers`
- `GET /healthz`
- `GET /readyz`

Use UUID IDs, explicit units in fields, discriminated job-type validation, and hard parameter bounds.

`/healthz` reports process liveness without checking dependencies. `/readyz` reports
dependency readiness by running `SELECT 1` against PostgreSQL.
Worker registration and `/v1/workers` are deferred until the worker implementation phase.

## Module boundaries

The job domain and state machine are independent of FastAPI, SQLAlchemy, Alembic, Valkey,
and infrastructure clients. API routes call application services; services coordinate domain
logic and repositories; repositories handle persistence. The M1 application factory does not
connect to external services during import or startup.

## Planned tables
- `jobs`: id, job_type, params, priority, status, attempt, worker_id, lease_expires_at, predicted_ms, queue_wait_ms, run_ms, result, error, timestamps.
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

Live PostgreSQL persistence and transition integration verification passed under CH-005. HTTP
health/readiness and cancellation conflict responses were verified through ASGI transport; CH-006
is resolved.
