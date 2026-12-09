# NeuralFlow — Repository File Structure

Status: PROPOSED. Replace with actual tree as files are created.

```text
neuralflow/
├── AGENTS.md
├── README.md
├── pyproject.toml
├── docker-compose.yml
├── .env.example
├── .gitignore
├── .github/workflows/tests.yml
├── docs/
│   ├── README_DOCUMENTATION.md
│   ├── PROJECT_STATUS.md
│   ├── ARCHITECTURE.md
│   ├── FILE_STRUCTURE.md
│   ├── CHANGELOG.md
│   ├── DECISIONS.md
│   ├── CONTRIBUTIONS.md
│   ├── CHALLENGES.md
│   └── SESSION_LOG.md
├── src/neuralflow/
│   ├── api/
│   ├── db/
│   ├── jobs/
│   ├── queue/
│   ├── scheduler/
│   ├── workers/
│   ├── ml/
│   └── dashboard/
├── scripts/
│   ├── train_model.py
│   └── run_benchmark.py
└── tests/
    ├── unit/
    ├── integration/
    └── chaos/
```

## File responsibility register

| Path | Responsibility | Status | Origin | Tests |
|---|---|---|---|---|
| `src/neuralflow/api/` | REST endpoints | PLANNED | TBD | TBD |
| `src/neuralflow/scheduler/` | Scheduling and dispatch | PLANNED | TBD | TBD |
| `src/neuralflow/workers/` | Worker lifecycle and execution | PLANNED | TBD | TBD |
| `src/neuralflow/ml/` | Training and inference | PLANNED | TBD | TBD |
| `tests/` | Automated verification | PLANNED | TBD | TBD |

Update this document whenever actual repository paths change. Do not list proposed paths as implemented.
