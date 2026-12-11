# NeuralFlow Documentation System

This folder is the portable project memory for NeuralFlow.

## Records
- `PROJECT_STATUS.md`: current phase, progress, blockers, next actions.
- `ARCHITECTURE.md`: current system design and data flows.
- `PROJECT_GUIDE.md`: start-to-finish learning guide to the stack, runtime flow, guarantees, configuration, files, and project limits.
- `BENCHMARKS.md`: measured benchmark methodology, results, and limits.
- Root `README.md`: public project overview, setup guide, and links to architecture and benchmark documentation.
- `FILE_STRUCTURE.md`: repository tree and file responsibilities.
- `CHANGELOG.md`: meaningful implementation changes.
- `DECISIONS.md`: decisions, alternatives, rationale, trade-offs.
- `CONTRIBUTIONS.md`: user vs AI-generated/assisted work.
- `CHALLENGES.md`: bugs, root causes, fixes, verification, lessons.
- `SESSION_LOG.md`: chronological work and handoffs.
- Root `AGENTS.md`: instructions for coding agents.

## Rules
1. Update status and session log after every meaningful work session.
2. Record actual changes in the changelog and non-obvious choices in the decision log.
3. Record bugs only with observed symptoms; mark root cause unconfirmed until verified.
4. Update file structure when repository paths change.
5. Keep planned, implemented, and verified functionality distinct.
6. Preserve history. Correct mistakes with dated follow-up entries.
7. Attribute code honestly: USER-AUTHORED, AI-GENERATED, AI-ASSISTED, USER-MODIFIED-AI, JOINT, or REVIEWED.
8. Before switching tools or computers, record uncommitted work, failing tests, environment versions, and exact next steps.

Status vocabulary: PLANNED, IN PROGRESS, IMPLEMENTED, VERIFIED, BLOCKED, DEFERRED, REMOVED.
