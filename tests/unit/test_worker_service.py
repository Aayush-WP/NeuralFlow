from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from neuralflow.workers.errors import WorkerAlreadyRegistered, WorkerNotFound
from neuralflow.workers.models import Worker
from neuralflow.workers.service import WorkerService
from neuralflow.workers.types import WorkerStatus


class FakeWorkerRepository:
    def __init__(self):
        self.workers: dict[str, Worker] = {}

    def register(self, worker):
        if worker.worker_id in self.workers:
            raise WorkerAlreadyRegistered(worker.worker_id)
        now = datetime.now(UTC)
        saved = replace(worker, last_heartbeat=now, created_at=now, updated_at=now)
        self.workers[worker.worker_id] = saved
        return saved

    def get(self, worker_id):
        return self.workers.get(worker_id)

    def list(self):
        return list(self.workers.values())

    def heartbeat(self, worker_id):
        worker = self.workers.get(worker_id)
        if worker is None:
            raise WorkerNotFound(worker_id)
        saved = replace(worker, last_heartbeat=datetime.now(UTC))
        self.workers[worker_id] = saved
        return saved

    def set_status(self, worker_id, status):
        worker = self.workers.get(worker_id)
        if worker is None:
            raise WorkerNotFound(worker_id)
        saved = replace(worker, status=status)
        self.workers[worker_id] = saved
        return saved


def test_worker_registration_status_heartbeat_and_availability():
    repository = FakeWorkerRepository()
    service = WorkerService(repository, heartbeat_timeout_seconds=30)

    worker = service.register("worker-1")

    assert worker.status is WorkerStatus.ACTIVE
    assert service.is_available(worker)
    assert service.list() == [worker]

    draining = service.set_status(worker.worker_id, WorkerStatus.DRAINING)
    assert not service.is_available(draining)

    active = service.set_status(worker.worker_id, WorkerStatus.ACTIVE)
    fresh = service.heartbeat(worker.worker_id)
    assert fresh.last_heartbeat >= active.last_heartbeat
    assert service.is_available(fresh)


def test_stale_or_missing_heartbeat_makes_worker_unavailable():
    service = WorkerService(FakeWorkerRepository(), heartbeat_timeout_seconds=30)
    now = datetime(2026, 12, 9, tzinfo=UTC)
    stale = Worker(
        worker_id="worker-old",
        status=WorkerStatus.ACTIVE,
        last_heartbeat=now - timedelta(seconds=31),
    )
    no_heartbeat = Worker(worker_id="worker-new")

    assert not service.is_available(stale, now)
    assert not service.is_available(no_heartbeat, now)


def test_duplicate_registration_and_missing_worker_errors_are_preserved():
    service = WorkerService(FakeWorkerRepository())
    service.register("worker-1")

    with pytest.raises(WorkerAlreadyRegistered):
        service.register("worker-1")
    with pytest.raises(WorkerNotFound):
        service.heartbeat("missing")
