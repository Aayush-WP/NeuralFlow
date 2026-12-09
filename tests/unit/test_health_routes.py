from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from neuralflow.api.app import create_app
from neuralflow.api.routes.health import healthz, readyz
from neuralflow.config import Settings


def make_request(readiness_check):
    app = create_app(
        settings=Settings(_env_file=None),
        readiness_check=readiness_check,
    )
    return SimpleNamespace(app=app)


def test_healthz_reports_process_liveness_without_dependencies():
    response = healthz()

    assert response == {"status": "ok"}


def test_readyz_reports_not_ready_when_dependency_check_fails():
    with pytest.raises(HTTPException) as raised:
        readyz(make_request(lambda: False))

    assert raised.value.status_code == 503
    assert raised.value.detail == "dependencies are not ready"


def test_readyz_reports_dependency_readiness():
    response = readyz(make_request(lambda: True))

    assert response == {"status": "ok"}


def test_readyz_reports_dependency_failure():
    with pytest.raises(HTTPException) as raised:
        readyz(make_request(lambda: False))

    assert raised.value.status_code == 503
