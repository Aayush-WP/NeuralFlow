from uuid import uuid4

import pytest

from neuralflow.jobs.errors import InvalidTransition, StaleAttempt
from neuralflow.jobs.models import Job
from neuralflow.jobs.state_machine import (
    MAX_ATTEMPTS,
    assign,
    cancel,
    complete,
    expire_lease,
    fail,
    start,
)
from neuralflow.jobs.types import JobStatus, JobType


def make_job() -> Job:
    return Job(job_type=JobType.PRIME_SIEVE, params={"limit": 100}, id=uuid4())


def test_job_moves_through_successful_lifecycle():
    assigned = assign(make_job(), "worker-1")
    running = start(assigned, attempt=1)
    completed = complete(running, attempt=1)

    assert assigned.status is JobStatus.ASSIGNED
    assert running.status is JobStatus.RUNNING
    assert completed.status is JobStatus.COMPLETED
    assert completed.attempt == 1


def test_assignment_records_a_valid_prediction_and_retry_clears_it():
    job = assign(make_job(), "worker-1", predicted_ms=12.5)
    retried = fail(start(job, attempt=1), attempt=1)

    assert job.predicted_ms == 12.5
    assert retried.status is JobStatus.QUEUED
    assert retried.predicted_ms is None


@pytest.mark.parametrize("prediction", [0.0, -1.0, float("inf"), float("nan")])
def test_assignment_rejects_invalid_runtime_predictions(prediction):
    with pytest.raises(ValueError, match="predicted_ms"):
        assign(make_job(), "worker-1", predicted_ms=prediction)


def test_failed_attempt_is_requeued_until_attempt_budget_is_exhausted():
    job = make_job()
    for expected_attempt in range(1, MAX_ATTEMPTS):
        job = assign(job, f"worker-{expected_attempt}")
        job = start(job, expected_attempt)
        job = fail(job, expected_attempt)
        assert job.status is JobStatus.QUEUED
        assert job.attempt == expected_attempt + 1

    job = assign(job, "worker-final")
    job = start(job, MAX_ATTEMPTS)
    job = fail(job, MAX_ATTEMPTS)

    assert job.status is JobStatus.FAILED
    assert job.attempt == MAX_ATTEMPTS


def test_expired_lease_uses_same_retry_and_fencing_rules():
    job = start(assign(make_job(), "worker-1"), attempt=1)
    retried = expire_lease(job, attempt=1)

    assert retried.status is JobStatus.QUEUED
    assert retried.attempt == 2
    with pytest.raises(StaleAttempt):
        complete(job, attempt=2)


def test_stale_attempt_cannot_complete_or_fail_current_attempt():
    job = start(assign(make_job(), "worker-1"), attempt=1)

    with pytest.raises(StaleAttempt):
        complete(job, attempt=0)
    with pytest.raises(StaleAttempt):
        fail(job, attempt=2)


@pytest.mark.parametrize("operation", [start, complete, fail, expire_lease])
def test_invalid_state_transitions_are_rejected(operation):
    job = make_job()

    with pytest.raises((InvalidTransition, StaleAttempt)):
        operation(job, 0)


def test_cancellation_is_allowed_for_non_terminal_jobs_only():
    queued = cancel(make_job())
    running = start(assign(make_job(), "worker-1"), attempt=1)
    cancelled = cancel(running)

    assert queued.status is JobStatus.CANCELLED
    assert cancelled.status is JobStatus.CANCELLED
    with pytest.raises(InvalidTransition):
        cancel(cancelled)
    with pytest.raises(InvalidTransition):
        cancel(complete(running, attempt=1))


def test_queued_job_at_attempt_limit_cannot_be_assigned():
    exhausted = Job(
        job_type=JobType.PRIME_SIEVE,
        params={"limit": 100},
        status=JobStatus.QUEUED,
        attempt=MAX_ATTEMPTS + 1,
    )

    with pytest.raises(InvalidTransition):
        assign(exhausted, "worker-1")
