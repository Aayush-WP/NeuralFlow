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
