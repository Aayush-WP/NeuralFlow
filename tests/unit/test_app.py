from fastapi import FastAPI

from neuralflow.api.app import create_app
from neuralflow.config import Settings


def test_create_app_returns_fastapi_application():
    app = create_app(settings=Settings(_env_file=None))

    assert isinstance(app, FastAPI)
    assert app.title == "NeuralFlow"


def test_create_app_accepts_readiness_check():
    app = create_app(settings=Settings(_env_file=None), readiness_check=lambda: True)

    assert app.state.readiness_check() is True
