"""Application service for job submission and lifecycle operations."""

from collections.abc import Sequence
from dataclasses import replace
from datetime import datetime
from typing import Protocol
from uuid import UUID

from neuralflow.jobs import state_machine
from neuralflow.jobs.models import Job
from neuralflow.jobs.types import JobStatus
from neuralflow.jobs.validation import JobSubmission


class JobRepository(Protocol):
    """Operations required by the job service."""

    def create(self, job: Job) -> Job: ...

    def get(self, job_id: UUID) -> Job | None: ...

    def list(self, status: JobStatus | None, limit: int) -> Sequence[Job]: ...

    def save_if_current(
        self, job: Job, expected_status: JobStatus, expected_attempt: int
    ) -> Job: ...

    def list_expired_leases(self, now: datetime, limit: int) -> Sequence[Job]: ...

    def list_queued_for_scheduling(self, limit: int) -> Sequence[Job]: ...

    def worker_loads(self) -> dict[str, int]: ...

    def active_jobs_by_worker(self) -> dict[str, Sequence[Job]]: ...


class JobNotFound(LookupError):
    """Raised when a requested job does not exist."""


class JobService:
    """Coordinate job use cases without HTTP or database-specific behavior."""

    def __init__(self, repository: JobRepository):
        self.repository = repository

    def create(self, submission: JobSubmission) -> Job:
        job = Job(
            job_type=submission.job_type,
            params=submission.params.model_dump(mode="json"),
            priority=submission.priority,
        )
        return self.repository.create(job)

    def get(self, job_id: UUID) -> Job:
        job = self.repository.get(job_id)
        if job is None:
            raise JobNotFound(str(job_id))
        return job

    def list(self, status: JobStatus | None, limit: int) -> Sequence[Job]:
        return self.repository.list(status, limit)

    def list_expired_leases(self, now: datetime, limit: int) -> Sequence[Job]:
        return self.repository.list_expired_leases(now, limit)

    def list_queued_for_scheduling(self, limit: int) -> Sequence[Job]:
        return self.repository.list_queued_for_scheduling(limit)

    def worker_loads(self) -> dict[str, int]:
        return self.repository.worker_loads()

    def active_jobs_by_worker(self) -> dict[str, Sequence[Job]]:
        return self.repository.active_jobs_by_worker()

    def cancel(self, job_id: UUID) -> Job:
        current = self.get(job_id)
        return self.repository.save_if_current(
            state_machine.cancel(current),
            expected_status=current.status,
            expected_attempt=current.attempt,
        )

    def assign(
        self,
        job_id: UUID,
        worker_id: str,
        lease_expires_at: datetime | None = None,
        predicted_ms: float | None = None,
    ) -> Job:
        current = self.get(job_id)
        updated = replace(
            state_machine.assign(current, worker_id, predicted_ms),
            lease_expires_at=lease_expires_at,
        )
        return self.repository.save_if_current(
            updated,
            expected_status=current.status,
            expected_attempt=current.attempt,
        )

    def start(self, job_id: UUID, attempt: int) -> Job:
        return self._attempt_transition(job_id, attempt, state_machine.start)

    def complete(self, job_id: UUID, attempt: int, result: dict | None = None) -> Job:
        return self._attempt_transition(
            job_id,
            attempt,
            state_machine.complete,
            result=result,
            error=None,
            lease_expires_at=None,
        )

    def fail(self, job_id: UUID, attempt: int, error: str | None = None) -> Job:
        return self._attempt_transition(
            job_id,
            attempt,
            state_machine.fail,
            error=error or "attempt failed",
            result=None,
            lease_expires_at=None,
        )

    def expire_lease(self, job_id: UUID, attempt: int) -> Job:
        return self._attempt_transition(
            job_id, attempt, state_machine.expire_lease, lease_expires_at=None
        )

    def _attempt_transition(self, job_id, attempt, transition, **changes) -> Job:
        current = self.get(job_id)
        updated = replace(transition(current, attempt), **changes)
        return self.repository.save_if_current(
            updated,
            expected_status=current.status,
            expected_attempt=current.attempt,
        )
