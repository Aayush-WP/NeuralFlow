"""FastAPI application factory."""

from collections.abc import Callable

from fastapi import FastAPI

from neuralflow.api.routes.dashboard import router as dashboard_router
from neuralflow.api.routes.health import router as health_router
from neuralflow.api.routes.jobs import router as jobs_router
from neuralflow.api.routes.workers import router as workers_router
from neuralflow.config import Settings, get_settings
from neuralflow.db.readiness import make_database_readiness_check


def create_app(
    settings: Settings | None = None,
    readiness_check: Callable[[], bool] | None = None,
) -> FastAPI:
    """Create a configured FastAPI application.

    Dependency checks are supplied by the infrastructure layer. This keeps
    application construction independent of PostgreSQL and Valkey clients.
    """

    resolved_settings = settings or get_settings()
    app = FastAPI(title=resolved_settings.app_name, debug=resolved_settings.debug)
    app.state.settings = resolved_settings
    app.state.readiness_check = readiness_check or make_database_readiness_check(resolved_settings)
    app.include_router(health_router)
    app.include_router(dashboard_router)
    app.include_router(jobs_router)
    app.include_router(workers_router)
    return app
