# NeuralFlow — Contribution and AI-Assistance Register

This is a provenance record, not a claim that every line can be attributed perfectly.

## Attribution categories

- USER-AUTHORED: user wrote the implementation.
- AI-GENERATED: coding agent generated the initial implementation.
- AI-ASSISTED: user wrote/modified implementation with AI suggestions.
- USER-MODIFIED-AI: user materially changed AI-generated code.
- JOINT: authorship is mixed.
- REVIEWED: reviewed/tested but did not author.

Name the AI tool/model when known. If unknown, say `Unknown / not recorded`.

## Initial planning provenance

| Date | Work item | Attribution | Evidence / notes |
|---|---|---|---|
| 2026-12-09 | Selected NeuralFlow direction and target | User decision following discussion | Conversation |
| 2026-12-09 | Initial broad concept and zero-cost stack proposal | ChatGPT-assisted planning | Conversation |
| 2026-12-09 | Supplied detailed 3-week architecture/build-plan PDF | User supplied; original author/tool not specified | Uploaded PDF |
| 2026-12-09 | Requested portable documentation and contribution tracking | User | Conversation |

## Phase 0 — Environment and infrastructure setup

| Date | Component/task | Person/tool | Category | Files/commit | Work done | Reviewed by | Verification |
|---|---|---|---|---|---|---|---|
| 2026-12-09 | WSL2 and Ubuntu environment | User; ChatGPT guidance | USER-AUTHORED / AI-ASSISTED | Outside repository | Installed and configured Ubuntu 24.04.5 under WSL2 | ChatGPT-assisted review | Ubuntu and WSL versions verified |
| 2026-12-09 | Git and repository initialization | User; ChatGPT guidance | USER-AUTHORED / AI-ASSISTED | `.git/`, initial commit `2957d1f` | Installed Git, configured identity and created initial commit | ChatGPT-assisted review | Git status clean after initial commit |
| 2026-12-09 | Python virtual environment | User; ChatGPT guidance | USER-AUTHORED / AI-ASSISTED | `.venv/` | Created and activated Python 3.12 virtual environment | ChatGPT-assisted review | Python and pip versions verified |
| 2026-12-09 | Docker Engine and Compose | User; ChatGPT guidance | USER-AUTHORED / AI-ASSISTED | WSL environment | Installed Docker Engine and Compose inside Ubuntu | ChatGPT-assisted review | Docker hello-world succeeded |
| 2026-12-09 | PostgreSQL and Valkey configuration | User; ChatGPT guidance | USER-AUTHORED / AI-ASSISTED | `compose.yaml` | Created Compose services, health checks, port bindings and storage configuration | ChatGPT-assisted review | Both containers healthy |
| 2026-12-09 | Environment configuration | User; ChatGPT guidance | USER-AUTHORED / AI-ASSISTED | `.env`, `.env.example`, `.gitignore` | Generated local database password, created placeholder template and verified ignore rules | ChatGPT-assisted review | `.env` ignored; permissions set to 600 |
| 2026-12-09 | Python dependency configuration | User; ChatGPT guidance | USER-AUTHORED / AI-ASSISTED | `requirements.txt` | Declared and installed initial Python dependencies | ChatGPT-assisted review | `pip check` passed |
| 2026-12-09 | Python tooling configuration | User; ChatGPT guidance | USER-AUTHORED / AI-ASSISTED | `pyproject.toml` | Configured pytest and Ruff | ChatGPT-assisted review | Ruff lint and format checks passed |
| 2026-12-09 | Python database/cache connectivity tests | User executed; ChatGPT supplied test commands | REVIEWED / AI-ASSISTED | Temporary terminal scripts | Verified SQLAlchemy/Psycopg and Redis client connectivity | ChatGPT-assisted review | PostgreSQL `SELECT 1`; Valkey `PING` |

## Documentation provenance

| Date | Work item | Attribution | Evidence / notes |
|---|---|---|---|
| 2026-12-10 | Start-to-finish project guide and README/documentation index links | Codex / GPT-6; AI-GENERATED | `docs/PROJECT_GUIDE.md`, `README.md`, documentation records; source and project decisions cross-checked; awaiting user review |
| 2026-12-09 | Initial documentation kit | ChatGPT-generated with user-requested scope | Documentation ZIP |
| 2026-12-09 | Project status update | ChatGPT-drafted; user entered and saved | `docs/PROJECT_STATUS.md` |
| 2026-12-09 | Repository structure update | ChatGPT-drafted; user entered and saved | `docs/FILE_STRUCTURE.md` |
| 2026-12-09 | Changelog update | ChatGPT-drafted; user entered and saved | `docs/CHANGELOG.md` |
| 2026-12-09 | Technical decision log update | ChatGPT-drafted; user entered and saved | `docs/DECISIONS.md` |
| 2026-12-09 | Contribution register update | ChatGPT-drafted; user entered and saved | `docs/CONTRIBUTIONS.md` |

## Application implementation

### README and benchmark documentation

| Date | Component/task | Person/tool | Category | Files/commit | Work done | Reviewed by | Verification |
|---|---|---|---|---|---|---|---|
| 2026-12-10 | Public README, architecture figure, dashboard screenshot, and measured benchmark report | Codex / GPT-6 and user-provided screenshot | AI-GENERATED / USER-AUTHORED | `README.md`, `docs/` | Added fresh-clone instructions, service startup and API usage, architecture visualization, actual benchmark results, and the user-provided dashboard capture | Awaiting user review | Commands and data cross-checked against project configuration, runner entry points, and saved benchmark report; image embed checked against asset |

### Phase 1 — Dashboard ordering correction

| Date | Component/task | Person/tool | Category | Files/commit | Work done | Reviewed by | Verification |
|---|---|---|---|---|---|---|---|
| 2026-12-10 | Newest-first job list and explicit dashboard count scope | Codex / GPT-6 | AI-GENERATED | Job repository, dashboard, tests, docs | Orders list results by creation time and ID descending; labels status counts as scoped to the latest 100 displayed jobs | Awaiting user review | 91 tests passed; Ruff, `pip check`, Alembic offline SQL, and diff checks passed |

### Phase 1 — M11 persisted ML runtime estimates

| Date | Component/task | Person/tool | Category | Files/commit | Work done | Reviewed by | Verification |
|---|---|---|---|---|---|---|---|
| 2026-12-10 | Persist and expose model runtime estimates; verify live worker behavior | Codex / GPT-6 | AI-GENERATED | `src/neuralflow/`, `alembic/`, `tests/`, `docs/` | Stores optional ML predictions atomically with assignment; adds live overlap, cancellation, worker-crash retry, and ML scheduler checks | Awaiting user review | 89 tests passed with one singleton-lock test deselected while a scheduler was active; live behavior checks passed |

### Phase 1 — M10 read-only operations dashboard

| Date | Component/task | Person/tool | Category | Files/commit | Work done | Reviewed by | Verification |
|---|---|---|---|---|---|---|---|
| 2026-12-10 | Read-only job and worker dashboard | Codex / GPT-6 | AI-GENERATED | `src/neuralflow/api/routes/dashboard.py`, `dashboard.html`, `tests/unit/test_dashboard.py`, `docs/` | Added a FastAPI-served page that polls existing list endpoints; no write controls or new Python dependency | Awaiting user review | Full suite passed: 79 tests, no skips; Ruff, formatting, pip check, and diff checks passed |

### Phase 1 — M9 measured-runtime model and benchmark replay

| Date | Component/task | Person/tool | Category | Files/commit | Work done | Reviewed by | Verification |
|---|---|---|---|---|---|---|---|
| 2026-12-10 | Measured-runtime Random Forest, opt-in ML policy, and fixed-seed replay benchmark | Codex / GPT-6 | AI-GENERATED | `src/neuralflow/ml/`, `src/neuralflow/scheduler/`, `tests/`, `docs/` | Trained from actual bounded child-process measurements; ML-earliest-completion falls back to Least-Loaded; benchmark replays identical measured service times five times per policy | Awaiting user review | 78 tests passed; benchmark measured 24 calibration and 90 trace executions; outputs ignored by Git |

### Phase 1 — M8 scheduler

| Date | Component/task | Person/tool | Category | Files/commit | Work done | Reviewed by | Verification |
|---|---|---|---|---|---|---|---|
| 2026-12-09 | Worker selection, durable dispatch, singleton process, and lease recovery | Codex / GPT-6 | AI-GENERATED | `src/neuralflow/scheduler/`, `src/neuralflow/jobs/`, `src/neuralflow/db/repositories/jobs.py`, `tests/`, `docs/` | Added Round Robin/Least-Loaded scheduling and PostgreSQL-first stream dispatch; ML-assisted policy remains deferred | Awaiting user review | 69 tests passed including 17 live PostgreSQL/Valkey integration tests and scheduler-to-worker execution; quality checks recorded in session log |

### Phase 1 — M7 worker execution

| Date | Component/task | Person/tool | Category | Files/commit | Work done | Reviewed by | Verification |
|---|---|---|---|---|---|---|---|
| 2026-12-09 | Per-worker stream consumption and bounded job execution | Codex / GPT-6 | AI-GENERATED | `src/neuralflow/workers/`, `tests/`, `docs/` | Added child-process execution for fixed MVP handlers, fenced durable result reporting, stream ACK and pending recovery; at M7 completion scheduler remained deferred | Awaiting user review | 60 tests passed including live PostgreSQL/Valkey integration; quality checks recorded in session log |

### Phase 1 — M6 worker registration and lifecycle

| Date | Component/task | Person/tool | Category | Files/commit | Work done | Reviewed by | Verification |
|---|---|---|---|---|---|---|---|
| 2026-12-09 | Worker identity, registration, status, heartbeat, and availability | Codex / GPT-6 | AI-GENERATED | `src/neuralflow/workers/`, worker API/DB files, `tests/`, `docs/` | Added the worker lifecycle foundation; scheduler and execution remain deferred | Awaiting user review | 50 tests passed, including 8 PostgreSQL integration tests and HTTP coverage |

### Phase 1 — M5 review corrections

| Date | Component/task | Person/tool | Category | Files/commit | Work done | Reviewed by | Verification |
|---|---|---|---|---|---|---|---|
| 2026-12-09 | Attempt bounds, atomic attempt/job persistence, rollback handling, and transition coverage | Codex / GPT-6 | AI-GENERATED | `src/neuralflow/`, `tests/`, `docs/` | Corrected M5 review findings; CH-005 and CH-006 subsequently resolved | Awaiting user review | 44 passed, including PostgreSQL integration and HTTP transport tests |

### Phase 1 — M1 project skeleton and FastAPI factory

| Date | Component/task | Person/tool | Category | Files/commit | Work done | Reviewed by | Verification |
|---|---|---|---|---|---|---|---|
| 2026-12-09 | Project skeleton, settings, FastAPI factory, liveness/readiness routes and unit tests | Codex / GPT-5 | AI-GENERATED | `src/neuralflow/`, `tests/unit/` | Added M1 backend foundation without database or worker behavior | Awaiting user review | 4 unit tests, Ruff lint and format checks passed |

### Phase 1 — M2 database foundation

| Date | Component/task | Person/tool | Category | Files/commit | Work done | Reviewed by | Verification |
|---|---|---|---|---|---|---|---|
| 2026-12-09 | SQLAlchemy infrastructure, Alembic baseline, PostgreSQL readiness, and migration test | Codex / GPT-5 | AI-GENERATED | `src/neuralflow/db/`, `alembic/`, `tests/integration/` | Added database engine/session infrastructure and versioned migration setup; no job tables yet | Awaiting user review | Unit tests, Ruff, formatting, pip check, and offline migration SQL passed; live PostgreSQL pending |

### Phase 1 — M3 job domain and state machine

| Date | Component/task | Person/tool | Category | Files/commit | Work done | Reviewed by | Verification |
|---|---|---|---|---|---|---|---|
| 2026-12-09 | Job types, bounded validation, domain models, lifecycle state machine, and unit tests | Codex / GPT-5 | AI-GENERATED | `src/neuralflow/jobs/`, `tests/unit/test_job_*.py` | Added infrastructure-independent MVP job rules, three-attempt fencing, retries, lease expiry, and cancellation semantics | Awaiting user review | 14 focused M3 tests passed; Ruff checks passed |

### Phase 1 — M4 persistence and job API

| Date | Component/task | Person/tool | Category | Files/commit | Work done | Reviewed by | Verification |
|---|---|---|---|---|---|---|---|
| 2026-12-09 | Job persistence models, repository, service layer, REST routes, and tests | Codex / GPT-5 | AI-GENERATED | `src/neuralflow/db/models/`, `src/neuralflow/db/repositories/`, `src/neuralflow/jobs/service.py`, `src/neuralflow/api/`, `tests/unit/test_job_*.py`, `tests/integration/test_job_persistence.py` | Added create/get/list/cancel application flow without worker or scheduler behavior | Awaiting user review | 31 unit tests passed; 2 PostgreSQL integration tests skipped; quality checks passed |

### Phase 1 — M5 transition correctness

| Date | Component/task | Person/tool | Category | Files/commit | Work done | Reviewed by | Verification |
|---|---|---|---|---|---|---|---|
| 2026-12-09 | Compare-and-set repository updates, fenced service transitions, retries, stale attempts, cancellation, and integration tests | Codex / GPT-5 | AI-GENERATED | `src/neuralflow/db/repositories/jobs.py`, `src/neuralflow/jobs/service.py`, `tests/integration/test_state_transitions.py`, `tests/integration/test_compare_and_set.py` | Prevented stale state writes using status/attempt fencing and added failure-path coverage | Awaiting user review | 33 unit tests passed; PostgreSQL integration tests skipped; quality checks passed |

Phase 1 implementation is complete through M5. PostgreSQL integration and HTTP transport verification passed.

## Contribution entry template

| Date | Component/task | Person/tool | Category | Files/commit | Work done | Reviewed by | Verification |
|---|---|---|---|---|---|---|---|
| YYYY-MM-DD | | | | | | | |

Do not label AI-generated code as user-authored. Record review separately from authorship. If provenance is unclear, mark it unknown.
