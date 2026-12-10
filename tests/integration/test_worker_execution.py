import time
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event, Lock
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from redis import Redis
from sqlalchemy import event
from sqlalchemy.exc import SQLAlchemyError

from neuralflow.config import Settings
from neuralflow.db.models.attempts import JobAttemptModel
from neuralflow.db.repositories.jobs import SqlAlchemyJobRepository
from neuralflow.db.repositories.workers import SqlAlchemyWorkerRepository
from neuralflow.db.session import get_session_factory
from neuralflow.jobs.service import JobService
from neuralflow.jobs.types import JobStatus, JobType
from neuralflow.jobs.validation import PrimeSieveJob
from neuralflow.workers.errors import WorkerAlreadyRegistered
from neuralflow.workers.execution import (
    JobExecutionCancelled,
    JobExecutionError,
    run_in_child_process,
)
from neuralflow.workers.service import WorkerService
from neuralflow.workers.stream import (
    WORKER_CONSUMER_GROUP,
    WorkerStreamConsumer,
    assignment_message,
    worker_stream_name,
)

pytestmark = pytest.mark.integration


def _create_assigned_job(session_factory, worker_id: str):
    with session_factory() as session:
        jobs = JobService(SqlAlchemyJobRepository(session))
        created = jobs.create(PrimeSieveJob(job_type=JobType.PRIME_SIEVE, params={"limit": 10}))
        return jobs.assign(created.id, worker_id)


def _consumer(worker_id, valkey_client: Redis, session_factory, settings, **kwargs):
    with session_factory() as session:
        try:
            WorkerService(SqlAlchemyWorkerRepository(session)).register(worker_id)
        except WorkerAlreadyRegistered:
            pass
    consumer = WorkerStreamConsumer(
        worker_id,
        valkey_client,
        session_factory,
        settings,
        **kwargs,
    )
    consumer.start()
    return consumer


def test_worker_consumes_assignment_executes_child_persists_result_then_acks(
    postgres_url, valkey_client
):
    command.upgrade(Config("alembic.ini"), "head")
    settings = Settings(_env_file=None, worker_job_timeout_seconds=10)
    session_factory = get_session_factory(postgres_url)
    worker_id = f"worker-exec-{uuid4()}"
    stream_name = worker_stream_name(worker_id)
    job = _create_assigned_job(session_factory, worker_id)

    try:
        consumer = _consumer(worker_id, valkey_client, session_factory, settings)
        message_id = valkey_client.xadd(
            stream_name,
            assignment_message(job.id, job.attempt),
        )

        assert consumer.run_once(block_ms=100)

        with session_factory() as session:
            completed = JobService(SqlAlchemyJobRepository(session)).get(job.id)
        assert completed.status is JobStatus.COMPLETED
        assert completed.result == {"limit": 10, "primes": [2, 3, 5, 7]}
        assert valkey_client.xpending(stream_name, WORKER_CONSUMER_GROUP)["pending"] == 0
        assert message_id

        consumer.stop()
        with session_factory() as session:
            stopped_worker = SqlAlchemyWorkerRepository(session).get(worker_id)
        assert stopped_worker is not None
        assert stopped_worker.status.value == "offline"
    finally:
        valkey_client.delete(stream_name)


def test_two_workers_run_child_processes_with_overlapping_intervals(postgres_url, valkey_client):
    command.upgrade(Config("alembic.ini"), "head")
    session_factory = get_session_factory(postgres_url)
    settings = Settings(_env_file=None, worker_job_timeout_seconds=10)
    worker_ids = [f"worker-overlap-{uuid4()}" for _ in range(2)]
    jobs = [_create_assigned_job(session_factory, worker_id) for worker_id in worker_ids]
    streams = [worker_stream_name(worker_id) for worker_id in worker_ids]
    start_barrier = Barrier(2)
    interval_lock = Lock()
    execution_intervals = []

    def timed_executor(job_type, params, timeout_seconds, should_cancel, heartbeat):
        start_barrier.wait(timeout=10)
        started = time.monotonic()
        result = run_in_child_process(
            job_type,
            params,
            timeout_seconds,
            should_cancel=should_cancel,
            heartbeat=heartbeat,
            poll_interval_seconds=0.01,
        )
        finished = time.monotonic()
        with interval_lock:
            execution_intervals.append((started, finished))
        return result

    consumers = [
        _consumer(
            worker_id,
            valkey_client,
            session_factory,
            settings,
            executor=timed_executor,
        )
        for worker_id in worker_ids
    ]
    try:
        for stream, job in zip(streams, jobs, strict=True):
            valkey_client.xadd(stream, assignment_message(job.id, job.attempt))

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(consumer.run_once, block_ms=100) for consumer in consumers]
            assert all(future.result(timeout=20) for future in futures)

        assert len(execution_intervals) == 2
        assert max(start for start, _finish in execution_intervals) < min(
            finish for _start, finish in execution_intervals
        )
        with session_factory() as session:
            completed = [JobService(SqlAlchemyJobRepository(session)).get(job.id) for job in jobs]
        assert all(job.status is JobStatus.COMPLETED for job in completed)
    finally:
        for consumer in consumers:
            consumer.stop()
        for stream in streams:
            valkey_client.delete(stream)


def test_running_job_cancellation_persists_cancelled_and_acks(postgres_url, valkey_client):
    command.upgrade(Config("alembic.ini"), "head")
    settings = Settings(_env_file=None, worker_job_timeout_seconds=10)
    session_factory = get_session_factory(postgres_url)
    worker_id = f"worker-cancel-running-{uuid4()}"
    stream_name = worker_stream_name(worker_id)
    job = _create_assigned_job(session_factory, worker_id)
    executor_started = Event()

    def wait_until_cancelled(_job_type, _params, _timeout, should_cancel, heartbeat):
        del heartbeat
        executor_started.set()
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if should_cancel():
                raise JobExecutionCancelled("job was cancelled")
            time.sleep(0.005)
        raise TimeoutError("test did not observe cancellation")

    consumer = _consumer(
        worker_id,
        valkey_client,
        session_factory,
        settings,
        executor=wait_until_cancelled,
    )
    valkey_client.xadd(stream_name, assignment_message(job.id, job.attempt))
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(consumer.run_once, block_ms=100)
            assert executor_started.wait(timeout=5)
            with session_factory() as session:
                running = JobService(SqlAlchemyJobRepository(session)).get(job.id)
                assert running.status is JobStatus.RUNNING
                cancelled = JobService(SqlAlchemyJobRepository(session)).cancel(job.id)
            assert cancelled.status is JobStatus.CANCELLED
            assert future.result(timeout=10)

        with session_factory() as session:
            saved = JobService(SqlAlchemyJobRepository(session)).get(job.id)
            attempt = session.get(JobAttemptModel, (job.id, job.attempt))
        assert saved.status is JobStatus.CANCELLED
        assert attempt.outcome == "cancelled"
        assert valkey_client.xpending(stream_name, WORKER_CONSUMER_GROUP)["pending"] == 0
    finally:
        consumer.stop()
        valkey_client.delete(stream_name)


def test_failed_handler_is_persisted_before_message_acknowledgement(postgres_url, valkey_client):
    command.upgrade(Config("alembic.ini"), "head")
    settings = Settings(_env_file=None, worker_job_timeout_seconds=10)
    session_factory = get_session_factory(postgres_url)
    worker_id = f"worker-fail-{uuid4()}"
    stream_name = worker_stream_name(worker_id)
    job = _create_assigned_job(session_factory, worker_id)

    def fail_executor(*_args, **_kwargs):
        raise JobExecutionError("synthetic handler failure")

    try:
        consumer = _consumer(
            worker_id,
            valkey_client,
            session_factory,
            settings,
            executor=fail_executor,
        )
        valkey_client.xadd(stream_name, assignment_message(job.id, job.attempt))

        assert consumer.run_once(block_ms=100)

        with session_factory() as session:
            retried = JobService(SqlAlchemyJobRepository(session)).get(job.id)
        assert retried.status is JobStatus.QUEUED
        assert retried.attempt == 2
        assert retried.error == "synthetic handler failure"
        assert valkey_client.xpending(stream_name, WORKER_CONSUMER_GROUP)["pending"] == 0
    finally:
        valkey_client.delete(stream_name)


def test_stale_pending_assignment_is_reclaimed_and_completed(postgres_url, valkey_client):
    command.upgrade(Config("alembic.ini"), "head")
    settings = Settings(_env_file=None, worker_job_timeout_seconds=10)
    session_factory = get_session_factory(postgres_url)
    worker_id = f"worker-recover-{uuid4()}"
    stream_name = worker_stream_name(worker_id)
    job = _create_assigned_job(session_factory, worker_id)

    with session_factory() as session:
        JobService(SqlAlchemyJobRepository(session)).start(job.id, job.attempt)

    try:
        consumer = _consumer(
            worker_id,
            valkey_client,
            session_factory,
            settings,
            consumer_name="restarted-consumer",
            reclaim_idle_ms=1,
        )
        valkey_client.xadd(stream_name, assignment_message(job.id, job.attempt))
        pending = valkey_client.xreadgroup(
            "neuralflow-workers",
            "crashed-consumer",
            {stream_name: ">"},
            count=1,
            block=100,
        )
        assert pending
        time.sleep(0.01)

        assert consumer.run_once(block_ms=100)

        with session_factory() as session:
            completed = JobService(SqlAlchemyJobRepository(session)).get(job.id)
        assert completed.status is JobStatus.COMPLETED
        assert valkey_client.xpending(stream_name, WORKER_CONSUMER_GROUP)["pending"] == 0
    finally:
        valkey_client.delete(stream_name)


def test_database_completion_failure_leaves_message_pending_for_recovery(
    postgres_url, valkey_client
):
    command.upgrade(Config("alembic.ini"), "head")
    settings = Settings(_env_file=None, worker_job_timeout_seconds=10)
    session_factory = get_session_factory(postgres_url)
    worker_id = f"worker-db-fail-{uuid4()}"
    stream_name = worker_stream_name(worker_id)
    job = _create_assigned_job(session_factory, worker_id)
    listener_registered = False

    def return_result(*_args, **_kwargs):
        return {"limit": 10, "primes": [2, 3, 5, 7]}

    try:
        consumer = _consumer(
            worker_id,
            valkey_client,
            session_factory,
            settings,
            executor=return_result,
            consumer_name="db-failure-consumer",
            reclaim_idle_ms=1,
        )
        valkey_client.xadd(stream_name, assignment_message(job.id, job.attempt))
        commits = 0

        def fail_completion_commit(session):
            nonlocal commits
            commits += 1
            if commits == 2:
                raise SQLAlchemyError("simulated completion persistence failure")

        event.listen(session_factory, "before_commit", fail_completion_commit)
        listener_registered = True
        with pytest.raises(SQLAlchemyError, match="simulated completion persistence failure"):
            consumer.run_once(block_ms=100)
        event.remove(session_factory, "before_commit", fail_completion_commit)
        listener_registered = False

        assert valkey_client.xpending(stream_name, WORKER_CONSUMER_GROUP)["pending"] == 1
        time.sleep(0.01)
        assert consumer.run_once(block_ms=100)

        with session_factory() as session:
            completed = JobService(SqlAlchemyJobRepository(session)).get(job.id)
        assert completed.status is JobStatus.COMPLETED
        assert valkey_client.xpending(stream_name, WORKER_CONSUMER_GROUP)["pending"] == 0
    finally:
        if listener_registered:
            event.remove(session_factory, "before_commit", fail_completion_commit)
        valkey_client.delete(stream_name)
