# NeuralFlow — Repository File Structure

Last updated: 2026-12-09

Status: Phase 0 complete. This document distinguishes existing files from planned application structure.

## Actual repository structure

```text
NeuralFlow/
├── AGENTS.md
├── HANDOFF_TEMPLATE.md
├── .gitignore
├── .env.example
├── compose.yaml
├── pyproject.toml
├── requirements.txt
└── docs/
    ├── README_DOCUMENTATION.md
    ├── PROJECT_STATUS.md
    ├── ARCHITECTURE.md
    ├── FILE_STRUCTURE.md
    ├── CHANGELOG.md
    ├── DECISIONS.md
    ├── CONTRIBUTIONS.md
    ├── CHALLENGES.md
    └── SESSION_LOG.md
```

The following are intentionally excluded from this tree:

- `.git/`: Git internal repository data.
- `.venv/`: Local Python virtual environment.
- `.env`: Local credentials and environment configuration; must never be committed.
- `.ruff_cache/`: Generated Ruff cache.

## File responsibility register

| Path | Responsibility | Status | Origin |
|---|---|---|---|
| `AGENTS.md` | Instructions and working conventions for coding agents | Existing | AI-assisted planning; user reviewed |
| `HANDOFF_TEMPLATE.md` | Template for transferring project context between sessions and agents | Existing | AI-assisted planning |
| `.gitignore` | Excludes secrets, virtual environments, caches and generated files | Existing | AI-assisted setup; user configured |
| `.env.example` | Documents required local environment variables using placeholders | Existing | AI-assisted setup; user configured |
| `compose.yaml` | Defines PostgreSQL and Valkey services | Existing | AI-assisted setup; user created |
| `pyproject.toml` | Pytest and Ruff project configuration | Existing | AI-assisted setup; user created |
| `requirements.txt` | Python dependency declarations | Existing | AI-assisted setup; user created |
| `docs/README_DOCUMENTATION.md` | Explains the documentation system | Existing | AI-assisted planning |
| `docs/PROJECT_STATUS.md` | Tracks current phase and completion status | Existing | AI-assisted planning; user updated |
| `docs/ARCHITECTURE.md` | Records system architecture and component interactions | Existing | AI-assisted planning |
| `docs/FILE_STRUCTURE.md` | Tracks actual and planned repository paths | Existing | AI-assisted planning; user updates |
| `docs/CHANGELOG.md` | Records meaningful project changes | Existing | AI-assisted planning |
| `docs/DECISIONS.md` | Records architectural and implementation decisions | Existing | AI-assisted planning |
| `docs/CONTRIBUTIONS.md` | Tracks user, AI-agent and other contributions | Existing | AI-assisted planning |
| `docs/CHALLENGES.md` | Records technical issues, investigation and resolutions | Existing | AI-assisted planning |
| `docs/SESSION_LOG.md` | Records work completed during each session | Existing | AI-assisted planning |

## Planned application structure

The following paths are planned, not implemented:

```text
src/
└── neuralflow/
    ├── api/
    ├── db/
    ├── jobs/
    ├── queue/
    ├── scheduler/
    ├── workers/
    ├── ml/
    └── dashboard/

scripts/
├── train_model.py
└── run_benchmark.py

tests/
├── unit/
├── integration/
└