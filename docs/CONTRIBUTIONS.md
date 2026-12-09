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
| 2026-12-09 | Initial documentation kit | ChatGPT-generated with user-requested scope | Documentation ZIP |
| 2026-12-09 | Project status update | ChatGPT-drafted; user entered and saved | `docs/PROJECT_STATUS.md` |
| 2026-12-09 | Repository structure update | ChatGPT-drafted; user entered and saved | `docs/FILE_STRUCTURE.md` |
| 2026-12-09 | Changelog update | ChatGPT-drafted; user entered and saved | `docs/CHANGELOG.md` |
| 2026-12-09 | Technical decision log update | ChatGPT-drafted; user entered and saved | `docs/DECISIONS.md` |
| 2026-12-09 | Contribution register update | ChatGPT-drafted; user entered and saved | `docs/CONTRIBUTIONS.md` |

## Application implementation

No application code contributions have been recorded yet.

This is intentional: Phase 0 establishes the environment and infrastructure; application implementation begins in Phase 1.

## Contribution entry template

| Date | Component/task | Person/tool | Category | Files/commit | Work done | Reviewed by | Verification |
|---|---|---|---|---|---|---|---|
| YYYY-MM-DD | | | | | | | |

Do not label AI-generated code as user-authored. Record review separately from authorship. If provenance is unclear, mark it unknown.
