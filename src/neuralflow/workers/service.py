"""Worker registration and lifecycle application service."""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import Protocol

from neuralflow.workers.models import Worker
from neuralflow.workers.types import WorkerStatus


class WorkerRepository(Protocol):
    """Persistence operations required by worker lifecycle use cases."""

    def register(self, worker: Worker) -> Worker: ...

    def get(self, worker_id: str) -> Worker | None: ...

    def list(self) -> Sequence[Worker]: ...

    def heartbeat(self, worker_id: str) -> Worker: ...

    def set_status(self, worker_id: str, status: WorkerStatus) -> Worker: ...


class WorkerService:
    """Coordinate worker registration, heartbeats, and availability."""

    def __init__(self, repository: WorkerRepository, heartbeat_timeout_seconds: int = 30):
        self.repository = repository
        self.heartbeat_timeout = timedelta(seconds=heartbeat_timeout_seconds)

    def register(self, worker_id: str) -> Worker:
        return self.repository.register(Worker(worker_id=worker_id))

    def list(self) -> Sequence[Worker]:
        return self.repository.list()

    def heartbeat(self, worker_id: str) -> Worker:
        return self.repository.heartbeat(worker_id)

    def set_status(self, worker_id: str, status: WorkerStatus) -> Worker:
        return self.repository.set_status(worker_id, status)

    def is_available(self, worker: Worker, now: datetime | None = None) -> bool:
        """Evaluate availability using the configured heartbeat timeout."""

        return worker.is_available(now or datetime.now(UTC), self.heartbeat_timeout)
