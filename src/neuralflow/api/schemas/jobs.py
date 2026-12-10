"""HTTP schemas for job endpoints."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from neuralflow.jobs.types import JobStatus, JobType


class JobResponse(BaseModel):
    """Serialized job state returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    job_type: JobType
    params: dict[str, Any]
    priority: int
    status: JobStatus
    attempt: int
    worker_id: str | None
    lease_expires_at: datetime | None
    predicted_ms: float | None
    result: dict[str, Any] | None
    error: str | None
    created_at: datetime | None
    updated_at: datetime | None
