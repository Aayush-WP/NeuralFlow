from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config

from neuralflow.api.routes.jobs import list_jobs
from neuralflow.db.models.jobs import JobModel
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
        listed = service.list(JobStatus.QUEUED, 10_000)
        assigned = service.assign(created.id, "prediction-worker", predicted_ms=24.75)
        assigned = service.get(assigned.id)
        cancelled = service.cancel(created.id)

    assert fetched.id == created.id
    assert created in listed
    assert assigned.predicted_ms == 24.75
    assert cancelled.status is JobStatus.CANCELLED


def test_job_list_returns_newest_100_in_descending_order(postgres_url):
    command.upgrade(Config("alembic.ini"), "head")
    session_factory = get_session_factory(postgres_url)
    base_time = datetime.now(UTC)
    records = [
        JobModel(
            id=uuid4(),
            job_type=JobType.PRIME_SIEVE.value,
            params={"limit": 10},
            priority=0,
            status=JobStatus.CANCELLED.value,
            attempt=0,
            created_at=base_time + timedelta(minutes=index // 2),
        )
        for index in range(105)
    ]
    expected_ids = [
        record.id
        for record in sorted(
            records,
            key=lambda record: (record.created_at, record.id),
            reverse=True,
        )[:100]
    ]

    with session_factory() as session:
        session.add_all(records)
        session.flush()
        actual = list_jobs(JobStatus.CANCELLED, 100, JobService(SqlAlchemyJobRepository(session)))

    assert [job.id for job in actual] == expected_ids
    assert len(actual) == 100
