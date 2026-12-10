"""Single-process scheduler for PostgreSQL jobs and per-worker Valkey streams."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from threading import Event

from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from neuralflow.config import Settings
from neuralflow.db.repositories.jobs import SqlAlchemyJobRepository
from neuralflow.db.repositories.workers import SqlAlchemyWorkerRepository
from neuralflow.jobs.errors import ConcurrentUpdate, InvalidTransition, StaleAttempt
from neuralflow.jobs.service import JobService
from neuralflow.scheduler.policies import LeastLoaded, WorkerPolicy
from neuralflow.workers.service import WorkerService
from neuralflow.workers.stream import assignment_message, worker_stream_name

logger = logging.getLogger(__name__)
SCHEDULER_ADVISORY_LOCK_KEY = 7_314_921_001


@dataclass(frozen=True)
class SchedulerCycle:
    """Counts of state changes performed in one scheduler poll cycle."""

    assigned: int = 0
    recovered: int = 0


class Scheduler:
    """Recover expired leases and dispatch queued jobs to available workers."""

    def __init__(
        self,
        redis_client,
        session_factory: sessionmaker[Session],
        settings: Settings,
        policy: WorkerPolicy | None = None,
        batch_size: int = 100,
        lease_seconds: int | None = None,
        job_repository_factory: Callable[[Session], SqlAlchemyJobRepository] | None = None,
    ) -> None:
        if batch_size < 1:
            raise ValueError("batch_size must be positive")
        self.redis = redis_client
        self.session_factory = session_factory
        self.settings = settings
        self.policy = policy or LeastLoaded()
        self.job_repository_factory = job_repository_factory or SqlAlchemyJobRepository
        self.batch_size = batch_size
        self.lease_seconds = max(
            lease_seconds or settings.scheduler_lease_seconds,
            settings.worker_job_timeout_seconds * 3,
        )

    def run_once(self) -> SchedulerCycle:
        """Recover leases, then assign and publish a bounded batch of queued jobs."""

        recovered = self._recover_expired_leases()
        with self.session_factory() as session:
            jobs = JobService(self.job_repository_factory(session))
            worker_repository = SqlAlchemyWorkerRepository(session)
            worker_service = WorkerService(
                worker_repository,
                heartbeat_timeout_seconds=self.settings.worker_heartbeat_timeout_seconds,
            )
            now = datetime.now(UTC)
            workers = [
                worker.worker_id
                for worker in worker_repository.list()
                if worker_service.is_available(worker, now)
            ]
            queued = jobs.list_queued_for_scheduling(self.batch_size)
            loads = jobs.worker_loads()
            backlogs = jobs.active_jobs_by_worker()
            assigned_count = 0
            for queued_job in queued:
                worker_id = self.policy.choose(workers, loads, queued_job, backlogs)
                if worker_id is None:
                    break
                predict_runtime_ms = getattr(self.policy, "predict_runtime_ms", None)
                predicted_ms = (
                    predict_runtime_ms(queued_job) if predict_runtime_ms is not None else None
                )
                try:
                    job = jobs.assign(
                        queued_job.id,
                        worker_id,
                        lease_expires_at=now + timedelta(seconds=self.lease_seconds),
                        predicted_ms=predicted_ms,
                    )
                except (ConcurrentUpdate, InvalidTransition, StaleAttempt):
                    continue

                # PostgreSQL is authoritative. A failed XADD leaves an expiring assignment
                # that this scheduler can recover and retry with a newer fenced attempt.
                self.redis.xadd(
                    worker_stream_name(worker_id), assignment_message(job.id, job.attempt)
                )
                loads[worker_id] = loads.get(worker_id, 0) + 1
                backlogs.setdefault(worker_id, []).append(job)
                assigned_count += 1
        return SchedulerCycle(assigned=assigned_count, recovered=recovered)

    def run_forever(self, stop_event: Event | None = None, poll_seconds: float = 0.5) -> None:
        """Run scheduler cycles until stopped; transient errors are logged and retried."""

        if poll_seconds <= 0:
            raise ValueError("poll_seconds must be positive")
        engine = self.session_factory.kw["bind"]
        with engine.connect() as lock_connection:
            acquired = lock_connection.scalar(
                text("SELECT pg_try_advisory_lock(:lock_key)"),
                {"lock_key": SCHEDULER_ADVISORY_LOCK_KEY},
            )
            lock_connection.commit()
            if not acquired:
                raise RuntimeError("another NeuralFlow scheduler already holds the database lock")
            try:
                self._run_loop(stop_event, poll_seconds)
            finally:
                lock_connection.execute(
                    text("SELECT pg_advisory_unlock(:lock_key)"),
                    {"lock_key": SCHEDULER_ADVISORY_LOCK_KEY},
                )
                lock_connection.commit()

    def _run_loop(self, stop_event: Event | None, poll_seconds: float) -> None:
        while stop_event is None or not stop_event.is_set():
            try:
                cycle = self.run_once()
                if cycle.assigned == 0 and cycle.recovered == 0:
                    _wait(stop_event, poll_seconds)
            except Exception:
                logger.exception("scheduler cycle failed")
                _wait(stop_event, poll_seconds)

    def _recover_expired_leases(self) -> int:
        now = datetime.now(UTC)
        recovered = 0
        with self.session_factory() as session:
            jobs = JobService(self.job_repository_factory(session))
            expired_jobs = jobs.list_expired_leases(now, self.batch_size)
            for expired_job in expired_jobs:
                try:
                    jobs.expire_lease(expired_job.id, expired_job.attempt)
                except (ConcurrentUpdate, InvalidTransition, StaleAttempt):
                    continue
                recovered += 1
        return recovered


def _wait(stop_event: Event | None, seconds: float) -> None:
    if stop_event is None:
        time.sleep(seconds)
    else:
        stop_event.wait(seconds)
