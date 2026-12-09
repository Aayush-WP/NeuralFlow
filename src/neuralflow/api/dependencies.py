"""FastAPI dependency wiring."""

from fastapi import Depends
from sqlalchemy.orm import Session

from neuralflow.db.repositories.jobs import SqlAlchemyJobRepository
from neuralflow.db.session import get_session
from neuralflow.jobs.service import JobService


def get_job_service(session: Session = Depends(get_session)) -> JobService:  # noqa: B008
    """Build the job service for one request."""

    return JobService(SqlAlchemyJobRepository(session))
