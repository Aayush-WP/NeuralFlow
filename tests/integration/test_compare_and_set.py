import pytest
from alembic import command
from alembic.config import Config

from neuralflow.db.repositories.jobs import SqlAlchemyJobRepository
from neuralflow.db.session import get_session_factory
from neuralflow.jobs.errors import ConcurrentUpdate
from neuralflow.jobs.models import Job
from neuralflow.jobs.service import JobService
from neuralflow.jobs.state_machine import cancel
from neuralflow.jobs.types import JobStatus, JobType
from neuralflow.jobs.validation import PrimeSieveJob

pytestmark = pytest.mark.integration


def test_compare_and_set_rejects_stale_cancellation(postgres_url):
    command.upgrade(Config("alembic.ini"), "head")
    session_factory = get_session_factory(postgres_url)

    with session_factory() as setup_session:
        setup_service = JobService(SqlAlchemyJobRepository(setup_session))
        created = setup_service.create(
            PrimeSieveJob(job_type=JobType.PRIME_SIEVE, params={"limit": 100})
        )

    with session_factory() as first_session, session_factory() as second_session:
        first_repository = SqlAlchemyJobRepository(first_session)
        second_repository = SqlAlchemyJobRepository(second_session)
        first_service = JobService(first_repository)
        stale = second_repository.get(created.id)

        first_service.cancel(created.id)

        assert stale is not None
        with pytest.raises(ConcurrentUpdate):
            second_repository.save_if_current(
                cancel(stale),
                expected_status=stale.status,
                expected_attempt=stale.attempt,
            )

    with session_factory() as verify_session:
        final = SqlAlchemyJobRepository(verify_session).get(created.id)

    assert isinstance(final, Job)
    assert final.status is JobStatus.CANCELLED
