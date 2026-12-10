from uuid import UUID, uuid4

import pytest

from neuralflow.jobs.errors import ConcurrentUpdate, StaleAttempt
from neuralflow.jobs.models import Job
from neuralflow.jobs.service import JobNotFound, JobService
from neuralflow.jobs.types import JobStatus, JobType
from neuralflow.jobs.validation import PrimeSieveJob


class FakeJobRepository:
    def __init__(self):
        self.jobs: dict[UUID, Job] = {}

    def create(self, job):
        self.jobs[job.id] = job
        return job

    def get(self, job_id):
        return self.jobs.get(job_id)

    def list(self, status, limit):
        jobs = list(self.jobs.values())
        if status is not None:
            jobs = [job for job in jobs if job.status is status]
        return jobs[:limit]

    def save_if_current(self, job, expected_status, expected_attempt):
        current = self.jobs[job.id]
        if current.status is not expected_status or current.attempt != expected_attempt:
            raise ConcurrentUpdate("stale write")
        self.jobs[job.id] = job
        return job


class ConflictJobRepository(FakeJobRepository):
    def save_if_current(self, job, expected_status, expected_attempt):
        raise ConcurrentUpdate("stale write")


def make_service():
    repository = FakeJobRepository()
    return JobService(repository), repository


def test_create_get_and_list_jobs():
    service, repository = make_service()
    submission = PrimeSieveJob(job_type=JobType.PRIME_SIEVE, params={"limit": 100})

    created = service.create(submission)

    assert created.status is JobStatus.QUEUED
    assert created.params == {"limit": 100}
    assert service.get(created.id) == created
    assert service.list(JobStatus.QUEUED, 10) == [created]
    assert repository.jobs[created.id] == created


def test_missing_job_raises_domain_error():
    service, _ = make_service()

    with pytest.raises(JobNotFound):
        service.get(uuid4())


def test_cancel_delegates_to_state_machine_and_repository():
    service, _ = make_service()
    submission = PrimeSieveJob(job_type=JobType.PRIME_SIEVE, params={"limit": 100})
    created = service.create(submission)

    cancelled = service.cancel(created.id)

    assert cancelled.status is JobStatus.CANCELLED


def test_service_retries_and_fences_attempts():
    service, _ = make_service()
    submission = PrimeSieveJob(job_type=JobType.PRIME_SIEVE, params={"limit": 100})
    created = service.create(submission)

    assigned = service.assign(created.id, "worker-1")
    running = service.start(assigned.id, 1)
    retried = service.fail(running.id, 1)

    assert retried.status is JobStatus.QUEUED
    assert retried.attempt == 2
    assert retried.predicted_ms is None
    with pytest.raises(StaleAttempt):
        service.complete(retried.id, 1)


def test_service_persists_assignment_runtime_prediction():
    service, _ = make_service()
    created = service.create(PrimeSieveJob(job_type=JobType.PRIME_SIEVE, params={"limit": 100}))

    assigned = service.assign(created.id, "worker-1", predicted_ms=24.75)

    assert assigned.predicted_ms == 24.75


def test_service_surfaces_compare_and_set_conflicts():
    repository = ConflictJobRepository()
    service = JobService(repository)
    submission = PrimeSieveJob(job_type=JobType.PRIME_SIEVE, params={"limit": 100})
    created = service.create(submission)

    with pytest.raises(ConcurrentUpdate):
        service.cancel(created.id)
