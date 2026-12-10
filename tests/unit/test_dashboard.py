from fastapi.testclient import TestClient

from neuralflow.api.app import create_app
from neuralflow.config import Settings


def test_dashboard_page_is_served_by_api():
    app = create_app(Settings(_env_file=None), readiness_check=lambda: True)

    with TestClient(app) as client:
        response = client.get("/dashboard")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Recent jobs" in response.text
    assert "Predicted runtime (ms)" in response.text
    assert "Workers" in response.text
    assert 'fetch("/v1/jobs?limit=100")' in response.text
    assert 'fetch("/v1/workers")' in response.text
    assert "Job status counts cover the latest 100 jobs shown below." in response.text
