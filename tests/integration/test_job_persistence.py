import pytest
from alembic import command
from alembic.config import Config

from neuralflow.db.repositories.jobs import SqlAlchemyJobRepository
from neuralflow.db.session import get_session_factory
from neuralflow.jobs.service import JobService
from neuralflow.jobs.types import JobStatus, JobType
from neuralflow.jobs.validation import PrimeSieveJob

pytestmark = pytest.mark.integration


def test_job_service_persists_create_get_list_and_cancel(postgres_url):
    command.upgrade(Config("alembic.ini"), "head")
    session_factory = get_session_factory(postgres_url)

    with session_factory() as session:
        service = JobService(SqlAlchemyJobRepository(session))
        submission = PrimeSieveJob(job_type=JobType.PRIME_SIEVE, params={"limit": 100})

        created = service.create(submission)
        fetched = service.get(created.id)
        listed = service.list(JobStatus.QUEUED, 10)
        cancelled = service.cancel(created.id)

    assert fetched.id == created.id
    assert created in listed
    assert cancelled.status is JobStatus.CANCELLED
