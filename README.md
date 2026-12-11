# NeuralFlow

NeuralFlow is a small, durable job-scheduling system for three bounded CPU workloads: matrix multiplication, prime sieve, and sorting. A FastAPI service accepts and reports jobs; one scheduler assigns queued jobs to workers; workers execute each job in a killable child process.

> **Project status:** M1–M11 are implemented and verified. The benchmark is a discrete-event replay of measured job durations, not a live multi-machine performance test. See [benchmark methodology and results](docs/BENCHMARKS.md).

## Architecture

![NeuralFlow architecture](docs/assets/architecture.svg)

PostgreSQL is the source of truth for jobs, attempts, and worker heartbeats. Valkey carries disposable per-worker streams. The scheduler commits an assignment before publishing it; attempt fencing and lease recovery handle retries. Delivery is **at least once**, not exactly once.

See [architecture details](docs/ARCHITECTURE.md) for state transitions, failure handling, and module boundaries.

New to the codebase? Start with the [start-to-finish project guide](docs/PROJECT_GUIDE.md), which explains the technology choices, job lifecycle, scheduling, persistence, configuration, file responsibilities, and key limitations.

## Dashboard

The read-only dashboard shows recent jobs, status counts for the displayed latest 100 jobs, and worker availability. Once the API is running, open <http://127.0.0.1:8000/dashboard>. API documentation is at <http://127.0.0.1:8000/docs>.

![NeuralFlow dashboard showing eleven completed jobs and two available workers](docs/assets/dashboard.png)

## Requirements

- Python 3.12
- Docker Engine and Docker Compose
- Git

The supplied Compose file runs PostgreSQL 17 and Valkey 8 bound to localhost. The Python API, scheduler, and workers run as local processes.

## Fresh-clone setup

```bash
git clone https://github.com/Aayush-WP/NeuralFlow.git
cd NeuralFlow
cp .env.example .env
```

Edit `.env` and replace `POSTGRES_PASSWORD` with a local password. Then create the environment, install dependencies, and start the services:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
docker compose up -d
```

Apply the database migrations:

```bash
PYTHONPATH=src .venv/bin/alembic -c alembic.ini upgrade head
```

Start each process in its own terminal from the repository root. Start the API:

```bash
PYTHONPATH=src .venv/bin/uvicorn neuralflow.main:app --reload
```

Start one or more workers, each with a unique stable ID:

```bash
PYTHONPATH=src .venv/bin/python -m neuralflow.workers.runner --worker-id worker-1
PYTHONPATH=src .venv/bin/python -m neuralflow.workers.runner --worker-id worker-2
```

Start exactly one scheduler process. Least-Loaded is the default policy:

```bash
PYTHONPATH=src .venv/bin/python -m neuralflow.scheduler.runner --policy least-loaded
```

Round Robin is also available with `--policy round-robin`. The optional ML policy is described below.

Check readiness at <http://127.0.0.1:8000/readyz> and the dashboard at <http://127.0.0.1:8000/dashboard>.

## Submit a job

For example, submit a bounded prime-sieve job:

```bash
curl -X POST http://127.0.0.1:8000/v1/jobs \
  -H 'Content-Type: application/json' \
  -d '{"job_type":"prime_sieve","params":{"limit":100000},"priority":1}'
```

The response includes the job UUID. Fetch its state and result with:

```bash
curl http://127.0.0.1:8000/v1/jobs/<job-uuid>
```

Supported job types are `matrix_multiplication`, `prime_sieve`, and `sorting`. Inputs are validated against hard limits; NeuralFlow does not execute user-supplied code. See the OpenAPI page at `/docs` for request schemas and the [architecture document](docs/ARCHITECTURE.md) for operational behavior.

## ML scheduling and benchmark

Least-Loaded remains the default. To train a local model from measured runs and replay fixed-seed workloads:

```bash
PYTHONPATH=src .venv/bin/python -m neuralflow.ml.benchmark \
  --seed 20261210 --jobs-per-workload 30 --workers 3 --repetitions 5
```

The command writes `data/generated/scheduler_benchmark.json` and `models/runtime_model.json`; both locations are ignored by Git. To opt the scheduler into ML-assisted earliest completion after training:

```bash
PYTHONPATH=src .venv/bin/python -m neuralflow.scheduler.runner \
  --policy ml-earliest-completion --model-path models/runtime_model.json
```

If the model is missing or lacks predictions, the scheduler falls back to Least-Loaded. Read the [benchmark report](docs/BENCHMARKS.md) before interpreting its results; the replay does not model worker contention or network variation.

## Development

Run the full test suite and quality checks from the repository root:

```bash
.venv/bin/python -m pytest -q -rs
.venv/bin/python -m ruff check .
.venv/bin/python -m ruff format --check .
.venv/bin/python -m pip check
```

Integration tests use the configured PostgreSQL and Valkey services. Project decisions, current status, challenges, and session history are kept in [`docs/`](docs/README_DOCUMENTATION.md).
