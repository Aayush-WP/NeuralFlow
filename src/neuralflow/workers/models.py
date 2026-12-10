"""Infrastructure-independent worker model."""

from dataclasses import dataclass
from datetime import datetime, timedelta

from neuralflow.workers.types import WorkerStatus


@dataclass(frozen=True)
class Worker:
    """Registered worker identity and reported lifecycle state."""

    worker_id: str
    status: WorkerStatus = WorkerStatus.ACTIVE
    last_heartbeat: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def is_available(self, now: datetime, heartbeat_timeout: timedelta) -> bool:
        """Return whether this worker can accept work at ``now``."""

        return (
            self.status is WorkerStatus.ACTIVE
            and self.last_heartbeat is not None
            and now - self.last_heartbeat <= heartbeat_timeout
        )
