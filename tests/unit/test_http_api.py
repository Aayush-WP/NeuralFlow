from uuid import uuid4

from fastapi.testclient import TestClient

from neuralflow.api.app import create_app
from neuralflow.api.dependencies import get_job_service
from neuralflow.config import Settings
from neuralflow.jobs.errors import ConcurrentUpdate


class ConflictService:
    def cancel(self, job_id):
        raise ConcurrentUpdate("stale write")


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
