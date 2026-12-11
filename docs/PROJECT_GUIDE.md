# NeuralFlow: a start-to-finish project guide

This guide is a learning map for the current NeuralFlow implementation. It explains the request path, the roles of the services, the technology choices, the code layout, and the operational guarantees and limits. It describes implemented behavior as found in the repository; it does not turn planned work into a claim that it already works.

For day-to-day setup, use the shorter [README](../README.md). For detailed state transitions and persistence boundaries, see [Architecture](ARCHITECTURE.md). The [decision record](DECISIONS.md) has the full history and alternatives. The [benchmark report](BENCHMARKS.md) contains methodology and actual recorded numbers.

## 1. NeuralFlow in one minute

NeuralFlow accepts a small set of bounded CPU jobs through an HTTP API. PostgreSQL stores the durable job, attempt, and worker state. A single scheduler chooses an available worker and writes a small assignment message to that worker's Valkey stream. The worker loads the authoritative job from PostgreSQL, starts a separate Python child process to execute the built-in algorithm, then stores the outcome in PostgreSQL before acknowledging the Valkey message.

The current built-in jobs are matrix multiplication, prime sieve, and sorting. A job can be attempted up to three times. Leases, compare-and-set (CAS) updates, and attempt numbers help recover work after failures and reject stale workers. Delivery is at-least-once: after a crash, the same work can execute again, but an old attempt must not overwrite a newer attempt's result.

```mermaid
flowchart LR
    Client[HTTP client] --> API[FastAPI API]
    Browser[Read-only dashboard] --> API
    API -->|create/read/cancel| PG[(PostgreSQL\nsource of truth)]
    Scheduler[Single scheduler] -->|find queued jobs\ncheck worker heartbeats| PG
    Scheduler -->|commit assignment + attempt| PG
    Scheduler -->|XADD assignment| Stream[(Valkey\nworker:id streams)]
    Stream --> Worker[Worker process]
    Worker -->|read job and mark running| PG
    Worker --> Child[Spawned child process\nbuilt-in algorithm]
    Child -->|result or error| Worker
    Worker -->|persist outcome, then XACK| PG
    Worker -->|XACK| Stream
    Scheduler -->|expire old leases / requeue| PG
```

PostgreSQL is authoritative. Valkey is a delivery mechanism and can be rebuilt from durable job state after a lost message; the scheduler's lease recovery handles assignments that were committed but never successfully delivered or completed.

## 2. Follow one job from submission to result

### Step A: API validates and creates it

The client calls `POST /v1/jobs` with a job type, parameters, and optional priority. FastAPI validates the shape, and the domain validation layer checks strict per-job bounds. The new row starts in `queued` state. NeuralFlow accepts only its three known algorithms; it does not run client-supplied Python or shell code.

Example request:

```json
{
  "job_type": "prime_sieve",
  "params": {"limit": 100000},
  "priority": 1
}
```

The API returns a UUID. `GET /v1/jobs/{id}` reads current persisted state. `GET /v1/jobs` returns a bounded list (up to 100) ordered newest-created first, with ID as a deterministic tie-breaker. `POST /v1/jobs/{id}/cancel` requests cancellation; invalid or conflicting transitions map to HTTP 409.

### Step B: scheduler recovers, selects, and assigns

The scheduler polls in cycles. Each cycle first checks for expired assignment leases, then finds active workers whose PostgreSQL heartbeat is recent, and then selects a bounded batch of queued jobs. Jobs are considered by priority (higher first), then queue age. The configured policy chooses a worker.

For each selected job, the scheduler commits an assignment and an attempt record to PostgreSQL using a fenced compare-and-set. It then adds `{job_id, attempt}` to that worker's stream, named `worker:<worker-id>`. Committing first means the database records intent even if Valkey is temporarily unavailable. If publish fails, the job's lease will expire and be retried.

Only one scheduler should run. The long-running loop obtains a PostgreSQL advisory lock and exits with an error if another scheduler owns it. This protects the single-scheduler MVP from two schedulers dispatching the same queued work.

### Step C: worker receives and checks the assignment

Each worker has a stable ID, registers it in PostgreSQL, and refreshes its heartbeat. Its consumer group reads only its own Valkey stream. Before execution, it fetches the job from PostgreSQL and checks that the worker ID, current attempt number, and job status still match the assignment. A duplicate, cancelled, missing, or stale message is acknowledged without applying an obsolete result.

### Step D: worker executes in a child process

The worker changes the job to `running`, then starts a spawned child process for the built-in algorithm. The parent can monitor cancellation and enforce the configured job timeout. This process boundary makes CPU-bound work killable and isolates its lifetime; starting a process and passing data through IPC adds overhead, especially for tiny jobs.

The worker persists success or failure before issuing Valkey `XACK`. If the worker crashes before the database write, the message remains pending and can be reclaimed. If it crashes after writing the result but before acknowledging, another delivery can happen; fencing and state checks prevent it from replacing the already-terminal state.

### Step E: retry, cancellation, or completion

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> assigned: scheduler assigns (attempt 1)
    assigned --> running: worker starts
    running --> completed: result persisted
    assigned --> queued: delivery/lease failure (attempt advances)
    running --> queued: execution failure or lease expiry (attempt advances)
    queued --> assigned: scheduler retries (up to attempt 3)
    assigned --> cancelled: cancel request
    running --> cancelled: cancel request / child stops
    queued --> cancelled: cancel request
    assigned --> failed: attempt 3 fails or expires
    running --> failed: attempt 3 fails or expires
```

The state machine permits at most three attempts. A failure or expired lease requeues while budget remains; after the final attempt it becomes `failed`. Cancellation is terminal. A worker may still be stopping when the API has persisted `cancelled`, so cancellation is a state guarantee, not a claim that no CPU instruction can run after the request returns.

## 3. Correctness concepts to know

| Concept | What it means here | Why it matters |
|---|---|---|
| PostgreSQL source of truth | Current job status, attempt, result/error, lease, and worker heartbeat are stored durably in PostgreSQL. | Valkey loss must not erase the authoritative lifecycle state. |
| At-least-once delivery | A message can be delivered more than once after a crash or reclaim. | Do not assume a job's function is executed exactly once. |
| Attempt fencing | Every assignment has an attempt number; writes include the expected attempt. | A worker from attempt 1 cannot overwrite attempt 2. |
| Compare-and-set | A SQL update only applies if ID, expected state, and expected attempt still match. | Concurrent cancellation, completion, or recovery cannot silently overwrite each other. |
| Lease | An assigned/running job has an expiry time used by the scheduler to detect abandoned work. | A dead worker does not hold a job forever. Lease timing should exceed expected execution duration. |
| Heartbeat | A worker periodically records liveness in PostgreSQL. | Scheduler avoids placing new work on an offline/stale worker. |
| Stream acknowledgement | Worker acknowledges a Valkey message only after handling/persisting its outcome or deciding it is stale. | Crashes leave unacknowledged messages available for pending-message recovery. |

These mechanisms reduce lost work and stale writes; they do not provide exactly-once computation. Built-in jobs are deterministic calculations, so re-running an attempt is safe. If future jobs have external side effects, those effects need their own idempotency design.

## 4. Technology stack and what to learn

| Technology | How NeuralFlow uses it | Why it fits this project | Useful concepts to learn |
|---|---|---|---|
| Python 3.12 | Application, algorithms, scheduler, workers, benchmark tooling | One language across API and background processes; standard multiprocessing supports killable child execution | modules, typing, exceptions, context managers, `multiprocessing` spawn, virtual environments |
| FastAPI | HTTP API, request/response schemas, health routes, dashboard hosting | Typed request validation and generated OpenAPI docs at `/docs` | routes, dependency injection, Pydantic models, HTTP status codes, ASGI |
| Pydantic / pydantic-settings | Validate request payloads and load settings from environment / `.env` | Centralizes strict data validation and configuration | model constraints, discriminated unions, environment variable naming |
| PostgreSQL 17 | Durable jobs, attempts, workers, heartbeat, leases | Transactions and conditional updates suit durable coordination and recovery | tables, indexes, transactions, isolation, `UPDATE ... WHERE`, timestamps, advisory locks |
| SQLAlchemy 2 | Python mapping and DB sessions/repositories | Keeps SQL persistence behind repository/service interfaces | ORM models, sessions, commit/rollback, query construction |
| Alembic | Versioned schema changes | Fresh clones and existing databases can move through the same migration history | migration revisions, `upgrade head`, reversible schema changes |
| Valkey 8 + Python Redis client | Per-worker streams, consumer groups, pending-message reclaim | Streams provide durable-enough transport and consumer-group semantics while PostgreSQL remains the authority | `XADD`, `XREADGROUP`, pending entries, `XAUTOCLAIM`, `XACK` |
| Uvicorn | Serves the FastAPI ASGI app | Simple local development server | ASGI server lifecycle, reload mode, bind address/port |
| Docker Compose | Runs local PostgreSQL and Valkey containers | Reproducible local infrastructure without containerizing Python processes | services, ports, volumes, health, `up -d`, `down` |
| pytest / HTTPX | Unit, API, and integration tests | Tests pure logic separately from external service behavior | fixtures, parametrization, ASGI transport, integration dependencies |
| Ruff | Python lint and formatting checks | Fast feedback on style and common errors | lint rules, formatter, CI checks |
| scikit-learn | Per-job-type runtime regression model for optional ML scheduling | Provides a local learned estimate from measured execution data | train/test data quality, model serialization, prediction error, fallback behavior |

Declared dependency ranges and development configuration live in `requirements.txt` and `pyproject.toml`. Docker image versions and local port/volume wiring are in `compose.yaml`. The actual resolved versions depend on the environment because the project does not use a fully locked dependency file.

### Why these choices were made

- **PostgreSQL over a queue as the database:** job state, attempts, and results need to survive broker loss and be queryable for API/dashboard/recovery.
- **Valkey streams over polling the database for assignments:** the scheduler places each assignment on a specific worker's stream and workers consume with a group. Stream messages stay small: the job payload remains in PostgreSQL.
- **A separate scheduler process:** scheduling can poll and recover independently from HTTP request handling. One process is enforced with an advisory lock to keep MVP coordination simple.
- **Child processes rather than threads for job execution:** a CPU-bound job can be terminated on timeout or cancellation, and does not block the worker's control loop in the same way. Process startup and IPC cost are real overheads.
- **Built-in bounded algorithms rather than arbitrary code:** input limits make resource use more predictable and avoid turning the service into a remote code execution endpoint.
- **ML as opt-in:** the model uses measured runtimes, and ML earliest-completion falls back to Least-Loaded if estimates are absent. The recorded benchmark has not shown a broad ML advantage.

The decision log is the source for exact alternatives and rationale: [DECISIONS.md](DECISIONS.md).

## 5. Scheduling policies

The scheduler supports three policies, selected with `--policy`:

1. **Round Robin (`round-robin`)**: rotates through available worker IDs in stable sorted order. Easy to understand and spreads assignments evenly by count; it does not account for job duration or worker capability.
2. **Least-Loaded (`least-loaded`)**: chooses the available worker with the fewest assigned and running jobs; worker ID breaks ties. This is the default. It balances job counts, not estimated CPU time.
3. **ML Earliest Completion (`ml-earliest-completion`)**: estimates the candidate job runtime and each worker's backlog runtime, then selects the lowest estimated finish. If the model or any needed prediction is unavailable, it falls back to Least-Loaded.

The optional model is trained by `python -m neuralflow.ml.benchmark`; a model path is supplied with `--model-path`. Benchmark results below are replay-based, not evidence that the live ML scheduler speeds up real cluster execution.

## 6. Persistence at a glance

The current schema has three central tables:

| Table | Stores |
|---|---|
| `jobs` | UUID, type, validated parameters, status, priority, attempt number, assigned worker, lease expiry, result/error, created/updated timestamps, and optional predicted runtime. |
| `job_attempts` | Per-attempt history and outcome/timing metadata. Assignment and outcome transitions write history with the job update transaction. |
| `workers` | Stable worker ID, lifecycle status, and last heartbeat timestamp. |

Alembic migrations in `alembic/versions/` create and extend this schema. Use migrations for schema changes; do not rely on ORM auto-creation for deployed databases. `src/neuralflow/db/repositories/` contains database reads/writes; `src/neuralflow/jobs/service.py` composes repository operations with domain transitions.

Valkey stores stream keys such as `worker:worker-1`, consumer groups, and pending-delivery state. It is disposable coordination state, not the long-term job database. PostgreSQL leases and job rows are what let the scheduler recover after a missing or abandoned stream message.

## 7. Run locally

The complete fresh-clone instructions and commands are in the [README](../README.md#fresh-clone-setup). At a high level:

1. Create `.env` from `.env.example` and set a local database password.
2. Create a Python 3.12 virtual environment and install `requirements.txt`.
3. Start PostgreSQL and Valkey with `docker compose up -d`.
4. Apply migrations with `PYTHONPATH=src .venv/bin/alembic -c alembic.ini upgrade head`.
5. Start Uvicorn, one or more workers with unique IDs, and exactly one scheduler in separate terminals.
6. Submit through `POST /v1/jobs`, inspect `/v1/jobs/{id}`, or open the read-only `/dashboard`.

The default local ports are PostgreSQL `5432`, Valkey `6379`, and API `8000`; environment settings can change the service ports and timeouts. Compose binds infrastructure ports to localhost. Keep `.env` private and do not expose this development API publicly; the current MVP does not implement authentication or authorization.

Example service commands from the repository root:

```bash
PYTHONPATH=src .venv/bin/uvicorn neuralflow.main:app --reload
PYTHONPATH=src .venv/bin/python -m neuralflow.workers.runner --worker-id worker-1
PYTHONPATH=src .venv/bin/python -m neuralflow.scheduler.runner --policy least-loaded
```

Start another worker with another stable ID (for example `worker-2`). `--reload` is for local API development. Only one scheduler should be active.

## 8. Input limits and job algorithms

The bounds in `src/neuralflow/jobs/validation.py` are part of the safety and capacity model. Current limits include matrix dimensions up to 64, prime sieve limit up to 1,000,000, sorting lists up to 100,000 values, and priority from -10 to 10. Numeric inputs must be finite and unexpected fields are rejected. Consult the validation module and OpenAPI schemas before constructing large loads.

The algorithms are intentionally small CPU examples, not optimized numeric kernels. In particular, matrix multiplication is pure Python and should not be compared with NumPy/BLAS performance. The prime sieve uses a bytearray sieve; sorting uses Python's built-in `sorted`.

## 9. ML model and benchmark: what the numbers do and do not say

`neuralflow.ml.benchmark` measures calibration and trace-job execution in spawned child processes. It trains a model from measured samples, creates fixed-seed arrival traces, measures each trace job once, then replays identical service times through Round Robin, Least-Loaded, and ML policies. This isolates scheduling choices from timing noise in each replay.

Recorded results (Python 3.12.3, WSL2, 20 logical CPUs, seed `20261210`, three simulated workers, 30 jobs per trace, five replays) showed ML makespan **1.35% lower** than Least-Loaded for the uniform-small trace and **unchanged** for mixed high-variance and bursty traces. ML decision overhead was higher. These are preliminary discrete-event replay results; the three workers are simulated slots, not three live NeuralFlow workers. The benchmark does not establish that NeuralFlow outperforms a laptop or delivers more throughput than local direct execution. Full methodology and all results: [BENCHMARKS.md](BENCHMARKS.md).

Benchmark artifacts (`data/generated/scheduler_benchmark.json` and `models/runtime_model.json`) are generated locally and ignored by Git. A new run measures runtimes again, so exact times may differ.

## 10. Dashboard and API

The dashboard at `/dashboard` is read-only. It polls the jobs and worker APIs and shows the latest 100 jobs; its job-status cards count only those displayed records, not all jobs in the database. Worker availability is computed from active status and a heartbeat newer than the configured timeout.

Useful routes:

| Route | Purpose |
|---|---|
| `GET /healthz` | Process liveness; does not prove PostgreSQL is ready. |
| `GET /readyz` | Readiness check that verifies PostgreSQL connectivity. |
| `POST /v1/jobs` | Validate and create a queued job. |
| `GET /v1/jobs` | List recent jobs, optionally filtered by status and bounded by limit. |
| `GET /v1/jobs/{id}` | Read one job and its persisted outcome/state. |
| `POST /v1/jobs/{id}/cancel` | Request a cancellation transition. |
| `/v1/workers/...` | Register workers, report heartbeat/status, and list workers. |
| `/docs` | Interactive OpenAPI documentation generated by FastAPI. |

Use `/readyz` after startup. `/healthz` is intentionally a lightweight liveness signal.

## 11. Which files do what

### Application and API

| Path | Responsibility |
|---|---|
| `src/neuralflow/main.py` | Application entry point and ASGI app export. |
| `src/neuralflow/config.py` | Typed settings, environment loading, and database URL construction. |
| `src/neuralflow/api/app.py` | FastAPI application factory and route registration. |
| `src/neuralflow/api/dependencies.py` | Shared API dependencies such as session/service construction. |
| `src/neuralflow/api/schemas/` | HTTP request and response models. |
| `src/neuralflow/api/routes/jobs.py` | Job creation, listing, retrieval, and cancellation endpoints. |
| `src/neuralflow/api/routes/workers.py` | Worker registration, heartbeat, status, and listing endpoints. |
| `src/neuralflow/api/routes/health.py` | Liveness and database readiness routes. |
| `src/neuralflow/api/routes/dashboard.py` | Serves the dashboard HTML. |
| `src/neuralflow/api/routes/dashboard.html` | Read-only browser UI and polling logic. |

### Domain and persistence

| Path | Responsibility |
|---|---|
| `src/neuralflow/jobs/types.py` | Job types, statuses, and attempt outcome enums. |
| `src/neuralflow/jobs/models.py` | Infrastructure-independent job value model. |
| `src/neuralflow/jobs/validation.py` | Strict job parameter and input bound validation. |
| `src/neuralflow/jobs/state_machine.py` | Pure legal transitions, retry budget, lease expiry, and cancellation rules. |
| `src/neuralflow/jobs/service.py` | Application operations coordinating transitions and persistence. |
| `src/neuralflow/jobs/errors.py` | Domain/concurrency exceptions. |
| `src/neuralflow/db/engine.py`, `session.py` | SQLAlchemy engine and session setup. |
| `src/neuralflow/db/models/` | ORM representations of jobs, attempts, and workers. |
| `src/neuralflow/db/repositories/` | SQL queries and durable compare-and-set writes. |
| `src/neuralflow/db/readiness.py` | Database readiness query. |
| `alembic/` and `alembic.ini` | Versioned database schema management. |

### Workers, scheduler, and ML

| Path | Responsibility |
|---|---|
| `src/neuralflow/workers/runner.py` | Worker command-line entry point and lifecycle. |
| `src/neuralflow/workers/service.py` | Worker registration, heartbeat, availability, and status rules. |
| `src/neuralflow/workers/stream.py` | Stream consumer, pending-message reclaim, fencing checks, persistence, and ACK. |
| `src/neuralflow/workers/execution.py` | Built-in algorithms and spawned child-process execution, timeout, and cancellation. |
| `src/neuralflow/workers/models.py`, `types.py`, `errors.py` | Worker domain types and errors. |
| `src/neuralflow/scheduler/runner.py` | Scheduler CLI, policy/model selection, and process startup. |
| `src/neuralflow/scheduler/service.py` | Polling cycles, lease recovery, assignment, dispatch, and singleton lock. |
| `src/neuralflow/scheduler/policies.py` | Round Robin, Least-Loaded, ML earliest-completion, and fallback. |
| `src/neuralflow/ml/work_features.py` | Converts bounded job parameters into model features. |
| `src/neuralflow/ml/runtime_model.py` | Fits, predicts, and persists per-job-type runtime estimates. |
| `src/neuralflow/ml/benchmark.py` | Calibration and fixed-seed policy replay benchmark CLI. |

### Tests, configuration, and project records

| Path | Responsibility |
|---|---|
| `tests/unit/` | Fast tests of domain rules, policies, API behavior, workers, dashboard, and ML without requiring live infrastructure for every case. |
| `tests/integration/` | Database/Valkey-backed persistence, migrations, scheduling, worker execution, lifecycle, and recovery tests. |
| `compose.yaml` | Local PostgreSQL and Valkey services. |
| `.env.example` | Configuration template with placeholders; copy to `.env`. |
| `requirements.txt`, `pyproject.toml` | Runtime/development dependency declarations and pytest/Ruff settings. |
| `docs/PROJECT_STATUS.md` | Milestone status and current verified state. |
| `docs/ARCHITECTURE.md` | Detailed design and data flow. |
| `docs/DECISIONS.md` | Decision history and rationale. |
| `docs/CHALLENGES.md` | Observed technical challenges and their status. |
| `docs/SESSION_LOG.md` | Chronological project work and handoffs. |
| `docs/FILE_STRUCTURE.md` | Repository structure and file responsibility register. |
| `docs/CONTRIBUTIONS.md` | Contribution attribution. |
| `docs/CHANGELOG.md` | Meaningful project changes. |

For the exhaustive current tree, see [FILE_STRUCTURE.md](FILE_STRUCTURE.md).

## 12. Configuration to recognize

Settings are read from environment variables and `.env`; `NEURALFLOW_` is the prefix for application-specific settings, while Compose database variables use `POSTGRES_` names.

| Setting | Default | Purpose |
|---|---:|---|
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_PORT` | local Compose defaults | PostgreSQL credentials, database, and host port. |
| `NEURALFLOW_DATABASE_URL` | composed from PostgreSQL settings | Optional full SQLAlchemy connection URL override. |
| `NEURALFLOW_VALKEY_URL` | `redis://127.0.0.1:6379/0` | Valkey connection URL. |
| `NEURALFLOW_WORKER_HEARTBEAT_TIMEOUT_SECONDS` | 30 | Age after which a worker heartbeat is stale. |
| `NEURALFLOW_WORKER_JOB_TIMEOUT_SECONDS` | 60 | Maximum execution time for a child job process. |
| `NEURALFLOW_SCHEDULER_LEASE_SECONDS` | 180 | Requested assignment lease; scheduler enforces a floor of three job timeouts. |

The exact supported settings and validation constraints are in `src/neuralflow/config.py`; `.env.example` documents the local environment. Never commit real credentials.

## 13. How to change the project safely

For a new job type, first decide the bounds and API shape, add its domain enum/schema and input validation, implement only a built-in handler, add feature extraction if it should be modeled, then add unit and integration coverage and update documentation. Keep execution independent from FastAPI and SQLAlchemy.

For a database field or index, edit the ORM model and add an Alembic migration. Test both migration upgrade and repository behavior against PostgreSQL. Do not silently alter existing data semantics.

For a state transition, update the pure state machine first, then repository CAS persistence and service orchestration, then worker/scheduler behavior and tests. Keep attempt fencing in every operation that can race with retries, cancellation, or lease recovery.

For a scheduling policy, implement the policy behind the shared selection contract, add deterministic unit tests, and replay identical benchmark traces. Do not claim a speedup from a single workload or from a simulated replay alone.

The current repo guidance asks contributors to run the full suite and checks after meaningful code changes. From the project root, the common commands are:

```bash
.venv/bin/python -m pytest -q -rs
.venv/bin/python -m ruff check .
.venv/bin/python -m ruff format --check .
.venv/bin/python -m pip check
```

Integration tests need PostgreSQL and Valkey configured and running. Tests that hold the scheduler advisory lock may conflict with a scheduler process already running, so stop the local scheduler while running the relevant integration suite.

## 14. Current scope, non-goals, and practical limits

- MVP workload types are matrix multiplication, prime sieve, and sorting, with hard parameter bounds.
- CPU work is isolated in child processes, but one worker process consumes one job at a time; increasing workers creates more independent worker processes, not threads in one worker.
- The intended deployment shape is a local/single-host MVP with one scheduler. Multi-machine deployment, Kubernetes, authentication, autoscaling, Prometheus, arbitrary user code, and unrelated job families are outside the current approved scope.
- PostgreSQL is durable authority; Valkey is disposable; delivery remains at-least-once.
- The benchmark is a measured discrete-event policy replay and a local runtime model exercise. It does not compare against direct local Python or optimized native libraries, and it does not prove cluster-level throughput scaling.
- The read-only dashboard is an operator convenience, not a complete monitoring/alerting system.

## 15. Glossary

| Term | Plain-language meaning |
|---|---|
| API | HTTP interface used by clients to submit, inspect, and cancel work. |
| Attempt | One execution try for a job, numbered 1 through 3. |
| CAS | “Only update if the row is still in the state I read.” |
| Consumer group | Valkey stream mechanism that tracks readers and unacknowledged messages. |
| Fencing token | The attempt number that distinguishes current work from stale work. |
| Heartbeat | Periodic timestamp showing that a worker process is alive. |
| Lease | Deadline after which the scheduler can consider an assignment abandoned. |
| Makespan | Time from the first job's arrival to the last completion in one replay. |
| Queue | Jobs in PostgreSQL with `queued` state; Valkey is not the source queue of truth. |
| Scheduler | Process that chooses a worker for each queued job and dispatches assignment messages. |
| Worker | Long-running process that consumes its stream and runs job child processes. |

## 16. Recommended reading order

1. Run the [README setup](../README.md#fresh-clone-setup) and submit one small job.
2. Read this guide's job lifecycle and correctness sections while watching `/dashboard` and `/docs`.
3. Read [ARCHITECTURE.md](ARCHITECTURE.md) alongside `jobs/state_machine.py`, `scheduler/service.py`, and `workers/stream.py`.
4. Read [DECISIONS.md](DECISIONS.md) to understand trade-offs and [CHALLENGES.md](CHALLENGES.md) for lessons from implementation.
5. Read [BENCHMARKS.md](BENCHMARKS.md) before interpreting policy performance.
6. Use [PROJECT_STATUS.md](PROJECT_STATUS.md) and [SESSION_LOG.md](SESSION_LOG.md) for current status and project history.
