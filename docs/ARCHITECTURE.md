# NeuralFlow — Architecture

Status: PROPOSED DESIGN. Update as implementation is completed and verified.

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

Use UUID IDs, explicit units in fields, discriminated job-type validation, and hard parameter bounds.

## Planned tables
- `jobs`: id, job_type, params, priority, status, attempt, worker_id, lease_expires_at, predicted_ms, queue_wait_ms, run_ms, result, error, timestamps.
- `job_attempts`: job_id, attempt, worker_id, started_at, finished_at, outcome.
- `workers`: id, status, last_heartbeat.
- `model_versions`: id, trained_at, metrics, file_path.

## Implementation status
No component is marked implemented or verified yet. Update with actual code references, deviations, and test evidence.
