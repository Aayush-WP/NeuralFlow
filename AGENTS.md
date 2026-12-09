# NeuralFlow — Instructions for AI Coding Agents

Before editing, read `docs/PROJECT_STATUS.md`, `docs/ARCHITECTURE.md`, `docs/DECISIONS.md`, `docs/FILE_STRUCTURE.md`, `docs/CHALLENGES.md`, `docs/CONTRIBUTIONS.md`, and `docs/SESSION_LOG.md`.
Treat documentation as project context, not proof that planned features already work. Inspect code and tests.

## Principles
- Correctness under failure and measured results matter more than feature count.
- PostgreSQL is source of truth; Valkey is disposable.
- Use per-worker Valkey streams so scheduler controls placement.
- One scheduler process in MVP.
- Use processes, not threads, for CPU-bound, killable job execution.
- Delivery is at-least-once; do not claim exactly-once execution.
- Use attempt-number fencing and compare-and-set state transitions.
- Maximum attempts: 3 unless a documented decision changes this.
- Policies: Round Robin, Least-Loaded, ML-assisted earliest completion.
- If model is absent, fall back to Least-Loaded.
- Train on measured data; never fabricate benchmark results.
- Use fixed-seed traces and replay identical workloads.
- Enforce hard input bounds. Do not execute arbitrary user-supplied code.

## MVP jobs
- Matrix multiplication
- Prime sieve
- Sorting

Do not add deferred features (image/CSV/ML-inference jobs, anomaly detection, Prometheus, multi-machine deployment, Kubernetes, etc.) unless the user approves a scope change.

## Workflow
1. Work on one milestone at a time.
2. Explain broad/destructive changes before applying them.
3. Make small reviewable changes.
4. Test state transitions, failure handling, and APIs.
5. Report exact test commands and outcomes; never claim tests passed unless run.
6. Do not silently change architecture; record decisions and rationale.
7. Keep secrets out of source control.
8. Keep fresh-clone setup documented.

## Documentation after meaningful work
Update relevant docs, especially `PROJECT_STATUS.md` and `SESSION_LOG.md`. Also update changelog, file structure, architecture, decisions, challenges, and contributions as applicable. Keep planned/implemented/verified status distinct.

## Attribution
Distinguish USER-AUTHORED, AI-GENERATED, AI-ASSISTED, USER-MODIFIED-AI, JOINT, and REVIEWED. Name your tool/model when known. Never attribute AI-generated code to the user merely because they ran or committed it.

## End-of-session report
Report changed files, tests/commands and outcomes, documentation updated, known issues, blockers, exact next steps, and uncommitted/unverified work.
