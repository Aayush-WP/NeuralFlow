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
