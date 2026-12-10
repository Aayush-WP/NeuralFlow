"""Infrastructure-independent job domain models."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from neuralflow.jobs.types import JobStatus, JobType


@dataclass(frozen=True)
class Job:
    """A job and its current state-machine data."""

    job_type: JobType
    params: dict[str, Any]
    id: UUID = field(default_factory=uuid4)
    priority: int = 0
    status: JobStatus = JobStatus.QUEUED
    attempt: int = 0
    worker_id: str | None = None
    lease_expires_at: datetime | None = None
    predicted_ms: float | None = None
    result: dict[str, Any] | None = None
    error: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(frozen=True)
class JobAttempt:
    """A single execution attempt, independent of persistence."""

    job_id: UUID
    attempt: int
    worker_id: str
