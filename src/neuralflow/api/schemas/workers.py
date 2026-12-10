"""HTTP schemas for worker registration and lifecycle operations."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

from neuralflow.workers.types import WorkerStatus

WorkerId = Annotated[
    str,
    StringConstraints(
        min_length=1,
        max_length=128,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]*$",
    ),
]


class WorkerRegistration(BaseModel):
    """Validated worker identity registration request."""

    model_config = ConfigDict(extra="forbid")

    worker_id: WorkerId


class WorkerStatusUpdate(BaseModel):
    """Validated lifecycle update request."""

    model_config = ConfigDict(extra="forbid")

    status: WorkerStatus


class WorkerResponse(BaseModel):
    """Worker lifecycle data and derived availability."""

    worker_id: str
    status: WorkerStatus
    last_heartbeat: datetime | None
    created_at: datetime | None
    updated_at: datetime | None
    available: bool
