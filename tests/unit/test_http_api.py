from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

from fastapi.testclient import TestClient

from neuralflow.api.app import create_app
from neuralflow.api.dependencies import get_job_service, get_worker_service
from neuralflow.config import Settings
from neuralflow.jobs.errors import ConcurrentUpdate
from neuralflow.jobs.models import Job
from neuralflow.jobs.types import JobStatus, JobType
from neuralflow.workers.errors import WorkerAlreadyRegistered, WorkerNotFound
from neuralflow.workers.service import WorkerService


class ConflictService:
    def cancel(self, job_id):
        raise ConcurrentUpdate("stale write")


class InMemoryWorkerRepository:
    def __init__(self):
        self.workers = {}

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
        worker = self.get(worker_id)
        if worker is None:
            raise WorkerNotFound(worker_id)
        saved = replace(worker, last_heartbeat=datetime.now(UTC))
        self.workers[worker_id] = saved
        return saved

    def set_status(self, worker_id, status):
        worker = self.get(worker_id)
        if worker is None:
            raise WorkerNotFound(worker_id)
        saved = replace(worker, status=status)
        self.workers[worker_id] = saved
        return saved


def test_health_and_readiness_over_http():
    app = create_app(Settings(_env_file=None), readiness_check=lambda: True)

    with TestClient(app) as client:
        health = client.get("/healthz")
        readiness = client.get("/readyz")

    assert health.status_code == 200
    assert health.json() == {"status": "ok"}
    assert readiness.status_code == 200
    assert readiness.json() == {"status": "ok"}


def test_cancel_conflict_is_returned_as_http_409():
    app = create_app(Settings(_env_file=None), readiness_check=lambda: True)
    app.dependency_overrides[get_job_service] = ConflictService

    with TestClient(app) as client:
        response = client.post(f"/v1/jobs/{uuid4()}/cancel")

    assert response.status_code == 409
    assert response.json() == {"detail": "stale write"}


def test_job_http_response_includes_persisted_runtime_estimate():
    job = Job(
        job_type=JobType.PRIME_SIEVE,
        params={"limit": 10},
        status=JobStatus.ASSIGNED,
        attempt=1,
        worker_id="worker-prediction",
        predicted_ms=321.5,
    )
    app = create_app(Settings(_env_file=None), readiness_check=lambda: True)
    app.dependency_overrides[get_job_service] = lambda: type(
        "JobServiceStub", (), {"get": lambda _self, _job_id: job}
    )()

    with TestClient(app) as client:
        response = client.get(f"/v1/jobs/{job.id}")

    assert response.status_code == 200
    assert response.json()["predicted_ms"] == 321.5


def test_worker_registration_heartbeat_status_and_availability_over_http():
    app = create_app(Settings(_env_file=None), readiness_check=lambda: True)
    worker_service = WorkerService(InMemoryWorkerRepository(), heartbeat_timeout_seconds=30)
    app.dependency_overrides[get_worker_service] = lambda: worker_service

    with TestClient(app) as client:
        registered = client.post("/v1/workers", json={"worker_id": "worker-http-1"})
        draining = client.patch("/v1/workers/worker-http-1/status", json={"status": "draining"})
        heartbeat = client.post("/v1/workers/worker-http-1/heartbeat")
        active = client.patch("/v1/workers/worker-http-1/status", json={"status": "active"})
        listing = client.get("/v1/workers")

    assert registered.status_code == 201
    assert registered.json()["status"] == "active"
    assert registered.json()["available"] is True
    assert draining.json()["available"] is False
    assert heartbeat.json()["available"] is False
    assert active.json()["available"] is True
    assert listing.json()[0]["worker_id"] == "worker-http-1"


def test_worker_http_errors_for_duplicate_and_missing_identity():
    app = create_app(Settings(_env_file=None), readiness_check=lambda: True)
    worker_service = WorkerService(InMemoryWorkerRepository())
    app.dependency_overrides[get_worker_service] = lambda: worker_service

    with TestClient(app) as client:
        first = client.post("/v1/workers", json={"worker_id": "worker-http-2"})
        duplicate = client.post("/v1/workers", json={"worker_id": "worker-http-2"})
        missing_heartbeat = client.post("/v1/workers/not-registered/heartbeat")
        invalid_id = client.post("/v1/workers", json={"worker_id": "contains spaces"})

    assert first.status_code == 201
    assert duplicate.status_code == 409
    assert missing_heartbeat.status_code == 404
    assert invalid_id.status_code == 422
