"""Job persistence operations."""

from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from neuralflow.db.models.attempts import JobAttemptModel
from neuralflow.db.models.jobs import JobModel
from neuralflow.jobs.errors import ConcurrentUpdate
from neuralflow.jobs.models import Job
from neuralflow.jobs.types import AttemptOutcome, JobStatus, JobType


class SqlAlchemyJobRepository:
    """Repository translating between domain jobs and SQLAlchemy records."""

    def __init__(self, session: Session):
        self.session = session

    def create(self, job: Job) -> Job:
        model = _to_model(job)
        try:
            self.session.add(model)
            self.session.commit()
            self.session.refresh(model)
        except Exception:
            self.session.rollback()
            raise
        return _to_domain(model)

    def get(self, job_id: UUID) -> Job | None:
        model = self.session.get(JobModel, job_id)
        return _to_domain(model) if model is not None else None

    def list(self, status: JobStatus | None, limit: int) -> Sequence[Job]:
        statement = (
            select(JobModel).order_by(JobModel.created_at.desc(), JobModel.id.desc()).limit(limit)
        )
        if status is not None:
            statement = statement.where(JobModel.status == status.value)
        return [_to_domain(model) for model in self.session.scalars(statement).all()]

    def list_queued_for_scheduling(self, limit: int) -> Sequence[Job]:
        """Return queued jobs by descending priority, then FIFO within priority."""

        statement = (
            select(JobModel)
            .where(JobModel.status == JobStatus.QUEUED.value)
            .order_by(JobModel.priority.desc(), JobModel.created_at, JobModel.id)
            .limit(limit)
        )
        return [_to_domain(model) for model in self.session.scalars(statement).all()]

    def worker_loads(self) -> dict[str, int]:
        """Count all assigned and running jobs by their current worker."""

        statement = (
            select(JobModel.worker_id, func.count())
            .where(
                JobModel.status.in_([JobStatus.ASSIGNED.value, JobStatus.RUNNING.value]),
                JobModel.worker_id.is_not(None),
            )
            .group_by(JobModel.worker_id)
        )
        return {worker_id: count for worker_id, count in self.session.execute(statement)}

    def active_jobs_by_worker(self) -> dict[str, Sequence[Job]]:
        """Return assigned/running jobs grouped by the worker that owns them."""

        statement = (
            select(JobModel)
            .where(
                JobModel.status.in_([JobStatus.ASSIGNED.value, JobStatus.RUNNING.value]),
                JobModel.worker_id.is_not(None),
            )
            .order_by(JobModel.worker_id, JobModel.created_at, JobModel.id)
        )
        backlogs: dict[str, list[Job]] = {}
        for model in self.session.scalars(statement):
            backlogs.setdefault(model.worker_id, []).append(_to_domain(model))
        return backlogs

    def list_expired_leases(self, now: datetime, limit: int) -> Sequence[Job]:
        """Return assigned/running jobs whose database lease has expired."""

        statement = (
            select(JobModel)
            .where(
                JobModel.status.in_([JobStatus.ASSIGNED.value, JobStatus.RUNNING.value]),
                JobModel.lease_expires_at.is_not(None),
                JobModel.lease_expires_at <= now,
            )
            .order_by(JobModel.lease_expires_at, JobModel.id)
            .limit(limit)
        )
        return [_to_domain(model) for model in self.session.scalars(statement).all()]

    def save_if_current(self, job: Job, expected_status: JobStatus, expected_attempt: int) -> Job:
        """Persist a transition only if the stored state is still the expected state."""

        statement = (
            update(JobModel)
            .where(
                JobModel.id == job.id,
                JobModel.status == expected_status.value,
                JobModel.attempt == expected_attempt,
            )
            .values(
                status=job.status.value,
                attempt=job.attempt,
                worker_id=job.worker_id,
                lease_expires_at=job.lease_expires_at,
                predicted_ms=job.predicted_ms,
                result=job.result,
                error=job.error,
                updated_at=func.now(),
            )
        )
        try:
            result = self.session.execute(statement)
            if result.rowcount != 1:
                self.session.rollback()
                raise ConcurrentUpdate(f"job {job.id} changed before the transition was saved")
            self._persist_attempt_transition(job, expected_status, expected_attempt)
            self.session.commit()
            saved = self.get(job.id)
            if saved is None:
                raise ConcurrentUpdate(f"job {job.id} disappeared during the transition")
            return saved
        except Exception:
            self.session.rollback()
            raise

    def _persist_attempt_transition(
        self, job: Job, expected_status: JobStatus, expected_attempt: int
    ) -> None:
        if job.status is JobStatus.ASSIGNED:
            self.session.add(
                JobAttemptModel(job_id=job.id, attempt=job.attempt, worker_id=job.worker_id)
            )
        elif job.status is JobStatus.RUNNING:
            attempt = self._get_attempt(job.id, expected_attempt)
            attempt.started_at = func.now()
        elif job.status is JobStatus.COMPLETED or (
            job.status is JobStatus.CANCELLED
            and expected_status in {JobStatus.ASSIGNED, JobStatus.RUNNING}
        ):
            attempt = self._get_attempt(job.id, expected_attempt)
            attempt.finished_at = func.now()
            attempt.outcome = (
                AttemptOutcome.COMPLETED.value
                if job.status is JobStatus.COMPLETED
                else AttemptOutcome.CANCELLED.value
            )
        elif job.status is JobStatus.QUEUED and expected_status in {
            JobStatus.ASSIGNED,
            JobStatus.RUNNING,
        }:
            attempt = self._get_attempt(job.id, expected_attempt)
            attempt.finished_at = func.now()
            attempt.outcome = (
                AttemptOutcome.EXPIRED.value if job.error is None else AttemptOutcome.FAILED.value
            )
        elif job.status is JobStatus.FAILED:
            attempt = self._get_attempt(job.id, expected_attempt)
            attempt.finished_at = func.now()
            attempt.outcome = AttemptOutcome.FAILED.value

    def _get_attempt(self, job_id: UUID, attempt_number: int) -> JobAttemptModel:
        attempt = self.session.get(JobAttemptModel, (job_id, attempt_number))
        if attempt is None:
            raise ConcurrentUpdate(
                f"job {job_id} has no persisted record for attempt {attempt_number}"
            )
        return attempt


def _to_model(job: Job) -> JobModel:
    return JobModel(
        id=job.id,
        job_type=job.job_type.value,
        params=job.params,
        priority=job.priority,
        status=job.status.value,
        attempt=job.attempt,
        worker_id=job.worker_id,
    )


def _to_domain(model: JobModel) -> Job:
    return Job(
        id=model.id,
        job_type=JobType(model.job_type),
        params=model.params,
        priority=model.priority,
        status=JobStatus(model.status),
        attempt=model.attempt,
        worker_id=model.worker_id,
        lease_expires_at=model.lease_expires_at,
        predicted_ms=model.predicted_ms,
        result=model.result,
        error=model.error,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )
