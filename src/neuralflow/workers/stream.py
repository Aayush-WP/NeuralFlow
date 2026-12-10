"""At-least-once consumer for a worker's dedicated Valkey stream."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Mapping
from threading import Event
from uuid import UUID, uuid4

from redis.exceptions import ResponseError
from sqlalchemy.orm import Session, sessionmaker

from neuralflow.config import Settings
from neuralflow.db.repositories.jobs import SqlAlchemyJobRepository
from neuralflow.db.repositories.workers import SqlAlchemyWorkerRepository
from neuralflow.jobs.errors import ConcurrentUpdate, InvalidTransition, StaleAttempt
from neuralflow.jobs.service import JobNotFound, JobService
from neuralflow.jobs.types import JobStatus
from neuralflow.workers.errors import WorkerAlreadyRegistered, WorkerNotFound
from neuralflow.workers.execution import (
    JobExecutionCancelled,
    JobExecutionError,
    run_in_child_process,
)
from neuralflow.workers.service import WorkerService
from neuralflow.workers.types import WorkerStatus

logger = logging.getLogger(__name__)

WORKER_STREAM_PREFIX = "worker:"
WORKER_CONSUMER_GROUP = "neuralflow-workers"


def worker_stream_name(worker_id: str) -> str:
    """Return the dedicated stream key for a worker identity."""

    return f"{WORKER_STREAM_PREFIX}{worker_id}"


def assignment_message(job_id: UUID | str, attempt: int) -> dict[str, str]:
    """Build the small scheduler-to-worker stream payload."""

    if attempt < 1:
        raise ValueError("attempt must be at least 1")
    return {"job_id": str(job_id), "attempt": str(attempt)}


class WorkerStreamConsumer:
    """Consume assignments, run bounded jobs, persist outcomes, then acknowledge."""

    def __init__(
        self,
        worker_id: str,
        redis_client,
        session_factory: sessionmaker[Session],
        settings: Settings,
        executor: Callable = run_in_child_process,
        consumer_name: str | None = None,
        reclaim_idle_ms: int | None = None,
    ):
        self.worker_id = worker_id
        self.stream_name = worker_stream_name(worker_id)
        self.redis = redis_client
        self.session_factory = session_factory
        self.settings = settings
        self.executor = executor
        self.consumer_name = consumer_name or f"{worker_id}-{uuid4()}"
        self.reclaim_idle_ms = reclaim_idle_ms or max(
            30_000, settings.worker_job_timeout_seconds * 2000
        )
        self.heartbeat_interval = min(10.0, settings.worker_heartbeat_timeout_seconds / 3)
        self._last_heartbeat = 0.0
        self._claim_cursor = "0-0"
        self._started = False

    def start(self) -> None:
        """Register or resume this identity and create its consumer group."""

        with self.session_factory() as session:
            service = _worker_service(session, self.settings)
            try:
                worker = service.register(self.worker_id)
            except WorkerAlreadyRegistered as exc:
                existing = SqlAlchemyWorkerRepository(session).get(self.worker_id)
                if existing is None:
                    raise WorkerNotFound(self.worker_id) from exc
                worker = service.heartbeat(self.worker_id)
                if worker.status is WorkerStatus.OFFLINE:
                    worker = service.set_status(self.worker_id, WorkerStatus.ACTIVE)
            self._last_heartbeat = time.monotonic()

        try:
            self.redis.xgroup_create(
                self.stream_name,
                WORKER_CONSUMER_GROUP,
                id="0-0",
                mkstream=True,
            )
        except ResponseError as exc:
            if "BUSYGROUP" not in str(exc):
                raise
        self._started = True

    def run_once(self, block_ms: int = 1000) -> bool:
        """Handle at most one claimed or new assignment; return whether one was found."""

        if not self._started:
            raise RuntimeError("worker consumer must be started before polling")
        self._heartbeat_if_due()
        if not self._may_accept_work():
            return False

        reclaimed = self._claim_pending()
        if reclaimed is not None:
            message_id, fields = reclaimed
            self._process_message(message_id, fields, recovered=True)
            return True

        new_message = self._read_new(block_ms)
        if new_message is None:
            return False
        message_id, fields = new_message
        self._process_message(message_id, fields, recovered=False)
        return True

    def run_forever(self, stop_event: Event | None = None) -> None:
        """Poll the worker stream until stopped; transient errors leave messages pending."""

        self.start()
        while stop_event is None or not stop_event.is_set():
            try:
                did_work = self.run_once()
                if not did_work:
                    if stop_event is not None:
                        stop_event.wait(0.5)
                    else:
                        time.sleep(0.5)
            except Exception:
                logger.exception("worker %s encountered a polling error", self.worker_id)
                if stop_event is not None:
                    stop_event.wait(1.0)
                else:
                    time.sleep(1.0)

    def stop(self) -> None:
        """Mark this worker offline after a graceful process shutdown."""

        with self.session_factory() as session:
            _worker_service(session, self.settings).set_status(self.worker_id, WorkerStatus.OFFLINE)

    def _heartbeat_if_due(self) -> None:
        if time.monotonic() - self._last_heartbeat < self.heartbeat_interval:
            return
        with self.session_factory() as session:
            _worker_service(session, self.settings).heartbeat(self.worker_id)
        self._last_heartbeat = time.monotonic()

    def _heartbeat_during_job(self) -> None:
        try:
            self._heartbeat_if_due()
        except Exception:
            logger.exception("worker %s heartbeat failed during job execution", self.worker_id)

    def _may_accept_work(self) -> bool:
        with self.session_factory() as session:
            service = _worker_service(session, self.settings)
            worker = SqlAlchemyWorkerRepository(session).get(self.worker_id)
            return worker is not None and service.is_available(worker)

    def _claim_pending(self) -> tuple[str, Mapping[str, str]] | None:
        cursor, messages, _deleted = self.redis.xautoclaim(
            self.stream_name,
            WORKER_CONSUMER_GROUP,
            self.consumer_name,
            self.reclaim_idle_ms,
            start_id=self._claim_cursor,
            count=1,
        )
        self._claim_cursor = _decode(cursor)
        if not messages:
            return None
        message_id, fields = messages[0]
        return _decode(message_id), fields

    def _read_new(self, block_ms: int) -> tuple[str, Mapping[str, str]] | None:
        response = self.redis.xreadgroup(
            WORKER_CONSUMER_GROUP,
            self.consumer_name,
            {self.stream_name: ">"},
            count=1,
            block=block_ms,
        )
        if not response:
            return None
        _stream, messages = response[0]
        if not messages:
            return None
        message_id, fields = messages[0]
        return _decode(message_id), fields

    def _process_message(
        self,
        message_id: str,
        fields: Mapping[str, str],
        recovered: bool,
    ) -> None:
        try:
            job_id, attempt = _parse_assignment(fields)
        except (KeyError, TypeError, ValueError):
            logger.warning(
                "discarding malformed assignment %s from %s", message_id, self.stream_name
            )
            self._ack(message_id)
            return

        with self.session_factory() as session:
            jobs = JobService(SqlAlchemyJobRepository(session))
            try:
                job = jobs.get(job_id)
            except JobNotFound:
                self._ack(message_id)
                return

            if job.attempt != attempt or job.worker_id != self.worker_id:
                self._ack(message_id)
                return

            if job.status is JobStatus.ASSIGNED:
                try:
                    job = jobs.start(job_id, attempt)
                except (ConcurrentUpdate, InvalidTransition, StaleAttempt):
                    current = jobs.get(job_id)
                    if not (
                        recovered
                        and current.status is JobStatus.RUNNING
                        and current.attempt == attempt
                        and current.worker_id == self.worker_id
                    ):
                        self._ack(message_id)
                        return
            elif not (
                recovered
                and job.status is JobStatus.RUNNING
                and job.attempt == attempt
                and job.worker_id == self.worker_id
            ):
                self._ack(message_id)
                return

            job_type = job.job_type
            params = job.params

        try:
            result = self.executor(
                job_type,
                params,
                self.settings.worker_job_timeout_seconds,
                should_cancel=lambda: self._is_cancelled(job_id, attempt),
                heartbeat=self._heartbeat_during_job,
            )
        except JobExecutionCancelled:
            if self._is_cancelled(job_id, attempt):
                self._ack(message_id)
            return
        except JobExecutionError as exc:
            with self.session_factory() as session:
                service = JobService(SqlAlchemyJobRepository(session))
                try:
                    service.fail(job_id, attempt, str(exc))
                except (ConcurrentUpdate, InvalidTransition, JobNotFound, StaleAttempt):
                    pass
            self._ack(message_id)
            return

        with self.session_factory() as session:
            service = JobService(SqlAlchemyJobRepository(session))
            try:
                service.complete(job_id, attempt, result=result)
            except (ConcurrentUpdate, InvalidTransition, JobNotFound, StaleAttempt):
                # A competing delivery or cancellation already advanced authoritative state.
                pass
        self._ack(message_id)

    def _is_cancelled(self, job_id: UUID, attempt: int) -> bool:
        try:
            with self.session_factory() as session:
                job = JobService(SqlAlchemyJobRepository(session)).get(job_id)
                return job.attempt == attempt and job.status is JobStatus.CANCELLED
        except Exception as exc:
            logger.debug("cancellation check failed for job %s: %s", job_id, exc)
            return False

    def _ack(self, message_id: str) -> None:
        self.redis.xack(self.stream_name, WORKER_CONSUMER_GROUP, message_id)


def _worker_service(session: Session, settings: Settings) -> WorkerService:
    return WorkerService(
        SqlAlchemyWorkerRepository(session),
        heartbeat_timeout_seconds=settings.worker_heartbeat_timeout_seconds,
    )


def _parse_assignment(fields: Mapping[str, str]) -> tuple[UUID, int]:
    job_id = UUID(_decode(fields["job_id"]))
    attempt = int(_decode(fields["attempt"]))
    if attempt < 1:
        raise ValueError("attempt must be at least 1")
    return job_id, attempt


def _decode(value) -> str:
    return value.decode() if isinstance(value, bytes) else str(value)
