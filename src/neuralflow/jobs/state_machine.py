"""Pure job lifecycle transitions."""

import math
from dataclasses import replace

from neuralflow.jobs.errors import InvalidTransition, StaleAttempt
from neuralflow.jobs.models import Job
from neuralflow.jobs.types import JobStatus

MAX_ATTEMPTS = 3


def assign(job: Job, worker_id: str, predicted_ms: float | None = None) -> Job:
    """Assign a queued job to a worker and begin its current attempt."""

    if job.status is not JobStatus.QUEUED:
        raise InvalidTransition(f"cannot assign a {job.status.value} job")
    if job.attempt > MAX_ATTEMPTS:
        raise InvalidTransition("cannot assign a job that exhausted its attempt budget")
    if not worker_id:
        raise ValueError("worker_id must not be empty")
    if predicted_ms is not None and (not math.isfinite(predicted_ms) or predicted_ms <= 0):
        raise ValueError("predicted_ms must be a positive finite duration")

    attempt = max(job.attempt, 1)
    return replace(
        job,
        status=JobStatus.ASSIGNED,
        attempt=attempt,
        worker_id=worker_id,
        predicted_ms=predicted_ms,
    )


def start(job: Job, attempt: int) -> Job:
    """Move an assigned job into execution after fencing its attempt."""

    _require_attempt(job, attempt)
    if job.status is not JobStatus.ASSIGNED:
        raise InvalidTransition(f"cannot start a {job.status.value} job")
    return replace(job, status=JobStatus.RUNNING)


def complete(job: Job, attempt: int) -> Job:
    """Complete a running job if the result belongs to the current attempt."""

    _require_attempt(job, attempt)
    if job.status is not JobStatus.RUNNING:
        raise InvalidTransition(f"cannot complete a {job.status.value} job")
    return replace(job, status=JobStatus.COMPLETED)


def fail(job: Job, attempt: int) -> Job:
    """Fail an attempt and retry it when the attempt budget remains."""

    _require_attempt(job, attempt)
    if job.status not in {JobStatus.ASSIGNED, JobStatus.RUNNING}:
        raise InvalidTransition(f"cannot fail a {job.status.value} job")
    return _retry_or_fail(job)


def expire_lease(job: Job, attempt: int) -> Job:
    """Recover an assigned or running job after its lease expires."""

    _require_attempt(job, attempt)
    if job.status not in {JobStatus.ASSIGNED, JobStatus.RUNNING}:
        raise InvalidTransition(f"cannot expire a {job.status.value} job")
    return _retry_or_fail(job)


def cancel(job: Job) -> Job:
    """Cancel any non-terminal job."""

    if job.status in {
        JobStatus.COMPLETED,
        JobStatus.FAILED,
        JobStatus.CANCELLED,
    }:
        raise InvalidTransition(f"cannot cancel a {job.status.value} job")
    return replace(job, status=JobStatus.CANCELLED, lease_expires_at=None)


def _require_attempt(job: Job, attempt: int) -> None:
    if attempt != job.attempt:
        raise StaleAttempt(f"attempt {attempt} is stale; current attempt is {job.attempt}")


def _retry_or_fail(job: Job) -> Job:
    if job.attempt >= MAX_ATTEMPTS:
        return replace(
            job,
            status=JobStatus.FAILED,
            worker_id=None,
            lease_expires_at=None,
            predicted_ms=None,
        )
    return replace(
        job,
        status=JobStatus.QUEUED,
        attempt=job.attempt + 1,
        worker_id=None,
        lease_expires_at=None,
        predicted_ms=None,
        result=None,
        error=None,
    )
