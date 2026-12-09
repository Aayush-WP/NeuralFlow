import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import event
from sqlalchemy.exc import SQLAlchemyError

from neuralflow.db.models.attempts import JobAttemptModel
from neuralflow.db.repositories.jobs import SqlAlchemyJobRepository
from neuralflow.db.session import get_session_factory
from neuralflow.jobs.errors import StaleAttempt
from neuralflow.jobs.service import JobService
from neuralflow.jobs.types import JobStatus, JobType
from neuralflow.jobs.validation import PrimeSieveJob

pytestmark = pytest.mark.integration


def test_retries_attempt_fencing_and_final_failure(postgres_url):
    command.upgrade(Config("alembic.ini"), "head")
    session_factory = get_session_factory(postgres_url)

    with session_factory() as session:
        service = JobService(SqlAlchemyJobRepository(session))
        created = service.create(PrimeSieveJob(job_type=JobType.PRIME_SIEVE, params={"limit": 100}))

        current = service.assign(created.id, "worker-1")
        current = service.start(current.id, 1)
        current = service.fail(current.id, 1)
        assert current.status is JobStatus.QUEUED
        assert current.attempt == 2

        with pytest.raises(StaleAttempt):
            service.complete(current.id, 1)

        current = service.assign(current.id, "worker-2")
        current = service.start(current.id, 2)
        current = service.fail(current.id, 2)
        current = service.assign(current.id, "worker-3")
        current = service.start(current.id, 3)
        current = service.fail(current.id, 3)

    assert current.status is JobStatus.FAILED
    assert current.attempt == 3


def test_successful_completion_persists_result_and_attempt_outcome(postgres_url):
    command.upgrade(Config("alembic.ini"), "head")
    session_factory = get_session_factory(postgres_url)

    with session_factory() as session:
        service = JobService(SqlAlchemyJobRepository(session))
        job = service.create(PrimeSieveJob(job_type=JobType.PRIME_SIEVE, params={"limit": 100}))
        job = service.assign(job.id, "worker-success")
        job = service.start(job.id, job.attempt)
        job = service.complete(job.id, job.attempt, result={"count": 25})
        attempt = session.get(JobAttemptModel, (job.id, job.attempt))

        assert job.status is JobStatus.COMPLETED
        assert job.result == {"count": 25}
        assert attempt.started_at is not None
        assert attempt.finished_at is not None
        assert attempt.outcome == "completed"


def test_lease_expiry_persists_attempt_outcome_and_clears_lease(postgres_url):
    command.upgrade(Config("alembic.ini"), "head")
    session_factory = get_session_factory(postgres_url)

    with session_factory() as session:
        service = JobService(SqlAlchemyJobRepository(session))
        job = service.create(PrimeSieveJob(job_type=JobType.PRIME_SIEVE, params={"limit": 100}))
        job = service.assign(job.id, "worker-expired")
        job = service.start(job.id, job.attempt)
        job = service.expire_lease(job.id, job.attempt)
        attempt = session.get(JobAttemptModel, (job.id, 1))

        assert job.status is JobStatus.QUEUED
        assert job.attempt == 2
        assert job.lease_expires_at is None
        assert attempt.finished_at is not None
        assert attempt.outcome == "expired"


def test_failed_commit_rolls_back_and_session_recovers(postgres_url):
    command.upgrade(Config("alembic.ini"), "head")
    session_factory = get_session_factory(postgres_url)

    with session_factory() as session:
        service = JobService(SqlAlchemyJobRepository(session))
        job = service.create(PrimeSieveJob(job_type=JobType.PRIME_SIEVE, params={"limit": 100}))

        should_fail = True

        def fail_commit_once(current_session):
            nonlocal should_fail
            if should_fail:
                should_fail = False
                raise SQLAlchemyError("simulated commit failure")

        event.listen(session, "before_commit", fail_commit_once)
        with pytest.raises(SQLAlchemyError, match="simulated commit failure"):
            service.assign(job.id, "worker-rollback")

        recovered = service.get(job.id)
        assert recovered.status is JobStatus.QUEUED
        assigned = service.assign(job.id, "worker-recovered")
        assert assigned.status is JobStatus.ASSIGNED
