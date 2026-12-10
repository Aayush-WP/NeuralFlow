"""FastAPI dependency wiring."""

from fastapi import Depends
from sqlalchemy.orm import Session

from neuralflow.config import get_settings
from neuralflow.db.repositories.jobs import SqlAlchemyJobRepository
from neuralflow.db.repositories.workers import SqlAlchemyWorkerRepository
from neuralflow.db.session import get_session
from neuralflow.jobs.service import JobService
from neuralflow.workers.service import WorkerService


def get_job_service(session: Session = Depends(get_session)) -> JobService:  # noqa: B008
    """Build the job service for one request."""

    return JobService(SqlAlchemyJobRepository(session))


def get_worker_service(session: Session = Depends(get_session)) -> WorkerService:  # noqa: B008
    """Build the worker service for one request."""

    settings = get_settings()
    return WorkerService(
        SqlAlchemyWorkerRepository(session),
        heartbeat_timeout_seconds=settings.worker_heartbeat_timeout_seconds,
    )
