# NeuralFlow — Project Status

Last updated: 2026-12-09
Current phase: Phase 0 — Environment and repository setup
Overall status: PLANNING / NOT YET IMPLEMENTED

## Goal
Build a local-first ML-assisted job scheduling and execution platform. It accepts predefined computational jobs through a REST API, schedules them across worker processes, handles worker failures, and uses a locally trained runtime predictor as one input to scheduling.

The main engineering focus is correctness under failure and measured results—not adding AI for its own sake.

## MVP scope
- Job types: matrix multiplication, prime sieve, sorting.
- REST API: submit, status, list, cancel.
- Three worker processes, one child process per job for timeout/cancellation.
- Scheduling: Round Robin, Least-Loaded, ML-assisted earliest completion.
- Fault handling: heartbeat, lease, reaper, capped retries.
- Random Forest runtime predictor evaluated against simple baselines.
- One-page Streamlit dashboard.
- Benchmark report, README, short demo.

## Phase checklist

### Phase 0 — Environment and repository
- [ ] Verify Windows version, RAM, CPU, free storage.
- [ ] Verify/install WSL2 and Ubuntu.
- [ ] Verify/install Docker Desktop or Docker Engine in WSL2.
- [ ] Create repository.
- [ ] Add Docker Compose for PostgreSQL and Valkey.
- [ ] Verify service connectivity.
- [ ] Add initial CI and documentation.

### Phase 1 — API and job state
- [ ] Define and test job state machine.
- [ ] Create PostgreSQL schema.
- [ ] Implement submit/status/list/cancel API.
- [ ] Validate parameters and enforce hard size limits.

### Phase 2 — Queue and workers
- [ ] Create per-worker Valkey streams.
- [ ] Implement worker processes and one child process per job.
- [ ] Implement acknowledgement, timeout, cancellation, heartbeat.
- [ ] Verify workers can drain a test workload.

### Phase 3 — Scheduling and recovery
- [ ] Implement Round Robin and Least-Loaded.
- [ ] Implement lease/reaper recovery.
- [ ] Test worker termination during a job.

### Phase 4 — ML
- [ ] Build seeded workload generator and benchmark trace.
- [ ] Collect real measured runtime data.
- [ ] Train/evaluate Random Forest and simple baselines.
- [ ] Implement ML-assisted earliest-completion policy.
- [ ] Fall back to Least-Loaded if model is unavailable.

### Phase 5 — Dashboard
- [ ] Show queue depth, worker state/load, predicted vs actual runtime.

### Phase 6 — Evaluation and handoff
- [ ] Replay identical traces across schedulers, at least five runs each.
- [ ] Record makespan, mean/p95 wait, throughput, worker utilization, scheduler overhead.
- [ ] Document wins and losses honestly.
- [ ] Complete README, architecture diagram, failure table, demo.

## Accepted design direction (planned until verified)
- PostgreSQL is the source of truth; Valkey is disposable.
- Per-worker queues allow scheduling policies to control placement.
- One scheduler process in MVP.
- Processes rather than threads for CPU-bound, killable jobs.
- At-least-once delivery with attempt-number fencing.
- Maximum attempts: 3.
- ML target: `log(run_ms)`.
- Cold-start fallback: Least-Loaded.

## Deferred
Image resizing, CSV and ML-inference jobs, priority sorted sets/aging, Oracle scheduler, IsolationForest anomaly detection, discrete-event simulator, Prometheus, Idempotency-Key header, Alembic migrations, multi-machine deployment.

## Blockers
None recorded. Environment not yet verified.

## Next actions
1. Inspect laptop specs and Windows environment.
2. Verify WSL2 and Docker.
3. Create repository and baseline structure.
4. Configure PostgreSQL and Valkey using Docker Compose.
5. Verify connectivity and record versions.

## History
- 2026-12-09: Initial status created from project discussion and user-supplied `NeuralFlow — 3-Week Build Plan and Architecture.pdf`.
