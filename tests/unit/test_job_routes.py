from uuid import uuid4

import pytest
from fastapi import HTTPException

from neuralflow.api.routes.jobs import cancel_job, get_job, list_jobs
from neuralflow.jobs.errors import ConcurrentUpdate
from neuralflow.jobs.models import Job
from neuralflow.jobs.service import JobNotFound
from neuralflow.jobs.types import JobStatus, JobType


class FakeService:
    def __init__(self, job=None):
        self.job = job

    def get(self, job_id):
        if self.job is None or self.job.id != job_id:
            raise JobNotFound(str(job_id))
        return self.job

    def list(self, status, limit):
        if self.job is None or (status is not None and self.job.status is not status):
            return []
        return [self.job][:limit]

    def cancel(self, job_id):
        return self.get(job_id)


class ConflictService(FakeService):
    def cancel(self, job_id):
        raise ConcurrentUpdate("stale write")


def make_job():
    return Job(job_type=JobType.PRIME_SIEVE, params={"limit": 100})


def test_get_job_maps_missing_job_to_not_found():
    with pytest.raises(HTTPException) as raised:
        get_job(uuid4(), FakeService())

    assert raised.value.status_code == 404


def test_list_jobs_passes_filter_and_limit_to_service():
    job = make_job()

    result = list_jobs(JobStatus.QUEUED, 1, FakeService(job))

    assert result == [job]


def test_cancel_job_maps_missing_job_to_not_found():
    with pytest.raises(HTTPException) as raised:
        cancel_job(uuid4(), FakeService())

    assert raised.value.status_code == 404


def test_cancel_job_maps_concurrent_update_to_conflict():
    job = make_job()

    with pytest.raises(HTTPException) as raised:
        cancel_job(job.id, ConflictService(job))

    assert raised.value.status_code == 409
