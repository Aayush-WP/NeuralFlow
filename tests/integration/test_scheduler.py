import time
from datetime import UTC, datetime, timedelta
from multiprocessing import get_context
from threading import Event
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from redis import Redis
from sqlalchemy import text, update

from neuralflow.config import Settings, get_settings
from neuralflow.db.models.attempts import JobAttemptModel
from neuralflow.db.models.jobs import JobModel
from neuralflow.db.repositories.jobs import SqlAlchemyJobRepository
from neuralflow.db.repositories.workers import SqlAlchemyWorkerRepository
from neuralflow.db.session import get_session_factory
from neuralflow.jobs.service import JobService
from neuralflow.jobs.types import JobStatus, JobType
from neuralflow.jobs.validation import PrimeSieveJob
from neuralflow.scheduler.policies import RoundRobin
from neuralflow.scheduler.service import SCHEDULER_ADVISORY_LOCK_KEY, Scheduler
from neuralflow.workers.service import WorkerService
from neuralflow.workers.stream import (
    WORKER_CONSUMER_GROUP,
    WorkerStreamConsumer,
    assignment_message,
    worker_stream_name,
)
from neuralflow.workers.types import WorkerStatus

pytestmark = pytest.mark.integration


def _register_worker(session_factory, worker_id: str):
    with session_factory() as session:
        return WorkerService(SqlAlchemyWorkerRepository(session)).register(worker_id)


def _create_job(session_factory):
    with session_factory() as session:
        return JobService(SqlAlchemyJobRepository(session)).create(
            PrimeSieveJob(job_type=JobType.PRIME_SIEVE, params={"limit": 10}, priority=10)
        )


def _run_blocking_worker(worker_id: str) -> None:
    """Run a test worker whose executor stays active until the process is killed."""

    settings = get_settings().model_copy(
        update={"worker_job_timeout_seconds": 1, "worker_heartbeat_timeout_seconds": 1}
    )
    redis_client = Redis.from_url(settings.valkey_url, decode_responses=True)
    consumer = WorkerStreamConsumer(
        worker_id,
        redis_client,
        get_session_factory(settings.database_url),
        settings,
        executor=lambda *_args, **_kwargs: time.sleep(60),
    )
    consumer.run_forever()


def _scoped_repository_factory(job_ids):
    """Keep persistent integration-test backlog from being scheduled by these cases."""

    class ScopedRepository(SqlAlchemyJobRepository):
        def list_queued_for_scheduling(self, limit):
            selected = [
                job
                for job_id in job_ids
                if (job := self.get(job_id)) is not None and job.status is JobStatus.QUEUED
            ]
            return sorted(
                selected,
                key=lambda job: (-job.priority, job.created_at, job.id),
            )[:limit]

        def list_expired_leases(self, now, limit):
            selected = [
                job
                for job_id in job_ids
                if (job := self.get(job_id)) is not None
                and job.status in {JobStatus.ASSIGNED, JobStatus.RUNNING}
                and job.lease_expires_at is not None
                and job.lease_expires_at <= now
            ]
            return sorted(selected, key=lambda job: (job.lease_expires_at, job.id))[:limit]

    return ScopedRepository


def test_scheduler_round_robin_persists_assignment_before_publishing(postgres_url, valkey_client):
    command.upgrade(Config("alembic.ini"), "head")
    session_factory = get_session_factory(postgres_url)
    settings = Settings(_env_file=None, scheduler_lease_seconds=30)
    workers = [f"sched-rr-{uuid4()}" for _ in range(2)]
    for worker_id in workers:
        _register_worker(session_factory, worker_id)
    jobs = [_create_job(session_factory) for _ in range(3)]

    published = {}

    class InspectingRedis:
        def xadd(self, stream, fields):
            with session_factory() as session:
                persisted = JobService(SqlAlchemyJobRepository(session)).get(fields["job_id"])
                assert persisted.status is JobStatus.ASSIGNED
                assert persisted.worker_id == stream.removeprefix("worker:")
                assert persisted.attempt == int(fields["attempt"])
                attempt = session.get(JobAttemptModel, (persisted.id, persisted.attempt))
                assert attempt is not None
            message_id = valkey_client.xadd(stream, fields)
            published.setdefault(stream, []).append(message_id)
            return message_id

    scheduler = Scheduler(
        InspectingRedis(),
        session_factory,
        settings,
        policy=RoundRobin(),
        batch_size=3,
        job_repository_factory=_scoped_repository_factory([job.id for job in jobs]),
    )

    result = scheduler.run_once()

    assert result.assigned == 3
    with session_factory() as session:
        saved = [JobService(SqlAlchemyJobRepository(session)).get(job.id) for job in jobs]
        registered = SqlAlchemyWorkerRepository(session).list()
        availability = WorkerService(
            SqlAlchemyWorkerRepository(session),
            heartbeat_timeout_seconds=settings.worker_heartbeat_timeout_seconds,
        )
        eligible_workers = sorted(
            worker.worker_id for worker in registered if availability.is_available(worker)
        )
    assert set(workers).issubset(eligible_workers)
    assert [job.worker_id for job in saved] == [
        eligible_workers[index % len(eligible_workers)] for index in range(3)
    ]
    assert all(job.status is JobStatus.ASSIGNED and job.lease_expires_at for job in saved)
    with session_factory() as session:
        service = JobService(SqlAlchemyJobRepository(session))
        for job in saved:
            service.cancel(job.id)
    for stream, message_ids in published.items():
        valkey_client.xdel(stream, *message_ids)


def test_scheduler_recovers_expired_assignment_after_dispatch_failure(postgres_url, valkey_client):
    command.upgrade(Config("alembic.ini"), "head")
    session_factory = get_session_factory(postgres_url)
    worker_id = f"sched-recover-{uuid4()}"
    _register_worker(session_factory, worker_id)
    job = _create_job(session_factory)

    class FailedPublish:
        def xadd(self, *_args, **_kwargs):
            raise ConnectionError("simulated Valkey outage")

    settings = Settings(_env_file=None, scheduler_lease_seconds=30)
    scheduler = Scheduler(
        FailedPublish(),
        session_factory,
        settings,
        lease_seconds=30,
        batch_size=1,
        job_repository_factory=_scoped_repository_factory([job.id]),
    )
    with pytest.raises(ConnectionError, match="simulated Valkey outage"):
        scheduler.run_once()

    with session_factory() as session:
        assigned = JobService(SqlAlchemyJobRepository(session)).get(job.id)
        assert assigned.status is JobStatus.ASSIGNED
        assert assigned.attempt == 1
        assert assigned.lease_expires_at is not None
        assert session.get(JobAttemptModel, (job.id, 1)) is not None
        session.execute(
            update(JobModel)
            .where(JobModel.id == job.id)
            .values(lease_expires_at=datetime.now(UTC) - timedelta(seconds=1))
        )
        session.commit()

    published = []

    class RecordingRedis:
        def xadd(self, stream, fields):
            message_id = valkey_client.xadd(stream, fields)
            published.append((stream, message_id))
            return message_id

    recovered_scheduler = Scheduler(
        RecordingRedis(),
        session_factory,
        settings,
        lease_seconds=30,
        batch_size=1,
        job_repository_factory=_scoped_repository_factory([job.id]),
    )
    cycle = recovered_scheduler.run_once()

    assert cycle.recovered == 1
    assert cycle.assigned == 1
    with session_factory() as session:
        retried = JobService(SqlAlchemyJobRepository(session)).get(job.id)
        old_attempt = session.get(JobAttemptModel, (job.id, 1))
        new_attempt = session.get(JobAttemptModel, (job.id, 2))
        assert retried.status is JobStatus.ASSIGNED
        assert retried.attempt == 2
        assert retried.worker_id is not None
        assert old_attempt.outcome == "expired"
        assert old_attempt.finished_at is not None
        assert new_attempt is not None
    assert len(published) == 1
    assert published[0][0] == f"worker:{retried.worker_id}"
    assert valkey_client.xlen(published[0][0]) >= 1
    with session_factory() as session:
        JobService(SqlAlchemyJobRepository(session)).cancel(job.id)
    valkey_client.xdel(*published[0])


def test_scheduler_recovers_expired_running_attempt(postgres_url, valkey_client):
    command.upgrade(Config("alembic.ini"), "head")
    session_factory = get_session_factory(postgres_url)
    worker_id = f"sched-running-{uuid4()}"
    _register_worker(session_factory, worker_id)
    job = _create_job(session_factory)
    with session_factory() as session:
        service = JobService(SqlAlchemyJobRepository(session))
        assigned = service.assign(
            job.id,
            worker_id,
            lease_expires_at=datetime.now(UTC) - timedelta(seconds=1),
        )
        service.start(job.id, assigned.attempt)

    published = []

    class RecordingRedis:
        def xadd(self, stream, fields):
            message_id = valkey_client.xadd(stream, fields)
            published.append((stream, message_id))
            return message_id

    scheduler = Scheduler(
        RecordingRedis(),
        session_factory,
        Settings(_env_file=None, worker_job_timeout_seconds=1, scheduler_lease_seconds=5),
        lease_seconds=5,
        batch_size=1,
        job_repository_factory=_scoped_repository_factory([job.id]),
    )
    cycle = scheduler.run_once()

    assert cycle.recovered == 1
    assert cycle.assigned == 1
    with session_factory() as session:
        recovered = JobService(SqlAlchemyJobRepository(session)).get(job.id)
        previous_attempt = session.get(JobAttemptModel, (job.id, 1))
        assert recovered.status is JobStatus.ASSIGNED
        assert recovered.attempt == 2
        assert recovered.worker_id is not None
        assert previous_attempt.outcome == "expired"
        assert previous_attempt.finished_at is not None
        assigned_worker_id = recovered.worker_id
    assert len(published) == 1
    assert published[0][0] == f"worker:{assigned_worker_id}"
    assert valkey_client.xlen(published[0][0]) >= 1
    with session_factory() as session:
        JobService(SqlAlchemyJobRepository(session)).cancel(job.id)
    valkey_client.xdel(*published[0])


def test_terminated_worker_lease_expiry_reassigns_and_retries(
    postgres_url, valkey_client, monkeypatch
):
    command.upgrade(Config("alembic.ini"), "head")
    session_factory = get_session_factory(postgres_url)
    settings = get_settings().model_copy(
        update={
            "worker_job_timeout_seconds": 1,
            "worker_heartbeat_timeout_seconds": 1,
            "scheduler_lease_seconds": 1,
        }
    )
    dead_worker = f"z-dead-{uuid4()}"
    replacement_worker = f"a-live-{uuid4()}"
    _register_worker(session_factory, dead_worker)
    _register_worker(session_factory, replacement_worker)
    job = _create_job(session_factory)
    with session_factory() as session:
        assigned = JobService(SqlAlchemyJobRepository(session)).assign(
            job.id,
            dead_worker,
            lease_expires_at=datetime.now(UTC) + timedelta(seconds=3),
        )
    dead_stream = worker_stream_name(dead_worker)
    replacement_stream = worker_stream_name(replacement_worker)
    valkey_client.xadd(dead_stream, assignment_message(job.id, assigned.attempt))
    worker_process = get_context("spawn").Process(
        target=_run_blocking_worker,
        args=(dead_worker,),
    )
    worker_process.start()
    replacement_consumer = None

    try:
        deadline = time.monotonic() + 10
        running = None
        while time.monotonic() < deadline:
            with session_factory() as session:
                running = JobService(SqlAlchemyJobRepository(session)).get(job.id)
            if running.status is JobStatus.RUNNING:
                break
            if worker_process.exitcode is not None:
                pytest.fail(f"worker exited before starting the job: {worker_process.exitcode}")
            time.sleep(0.01)
        assert running is not None and running.status is JobStatus.RUNNING

        worker_process.terminate()
        worker_process.join(timeout=5)
        assert worker_process.exitcode is not None

        while datetime.now(UTC) <= assigned.lease_expires_at:
            time.sleep(0.01)

        with session_factory() as session:
            WorkerService(
                SqlAlchemyWorkerRepository(session),
                heartbeat_timeout_seconds=settings.worker_heartbeat_timeout_seconds,
            ).heartbeat(replacement_worker)

        original_list = SqlAlchemyWorkerRepository.list

        def list_test_workers(repository):
            return [
                worker
                for worker in original_list(repository)
                if worker.worker_id in {dead_worker, replacement_worker}
            ]

        monkeypatch.setattr(SqlAlchemyWorkerRepository, "list", list_test_workers)
        scheduler = Scheduler(
            valkey_client,
            session_factory,
            settings,
            policy=RoundRobin(),
            batch_size=1,
            job_repository_factory=_scoped_repository_factory([job.id]),
        )
        cycle = scheduler.run_once()

        assert cycle.recovered == 1
        assert cycle.assigned == 1
        with session_factory() as session:
            reassigned = JobService(SqlAlchemyJobRepository(session)).get(job.id)
            expired_attempt = session.get(JobAttemptModel, (job.id, 1))
            retry_attempt = session.get(JobAttemptModel, (job.id, 2))
        assert reassigned.status is JobStatus.ASSIGNED
        assert reassigned.attempt == 2
        assert reassigned.worker_id == replacement_worker
        assert expired_attempt.outcome == "expired"
        assert retry_attempt is not None
        assert retry_attempt.worker_id == replacement_worker

        replacement_consumer = WorkerStreamConsumer(
            replacement_worker,
            valkey_client,
            session_factory,
            settings,
        )
        replacement_consumer.start()
        assert replacement_consumer.run_once(block_ms=100)
        with session_factory() as session:
            completed = JobService(SqlAlchemyJobRepository(session)).get(job.id)
        assert completed.status is JobStatus.COMPLETED
        assert completed.attempt == 2
    finally:
        if worker_process.is_alive():
            worker_process.terminate()
            worker_process.join(timeout=5)
        if replacement_consumer is not None:
            replacement_consumer.stop()
        with session_factory() as session:
            jobs = JobService(SqlAlchemyJobRepository(session))
            current = jobs.get(job.id)
            if current.status in {JobStatus.QUEUED, JobStatus.ASSIGNED, JobStatus.RUNNING}:
                jobs.cancel(job.id)
            workers = SqlAlchemyWorkerRepository(session)
            dead_record = workers.get(dead_worker)
            if dead_record is not None and dead_record.status is not WorkerStatus.OFFLINE:
                WorkerService(workers).set_status(dead_worker, WorkerStatus.OFFLINE)
        valkey_client.delete(dead_stream, replacement_stream)


def test_scheduler_dispatch_is_consumed_and_completed_by_worker(postgres_url, valkey_client):
    command.upgrade(Config("alembic.ini"), "head")
    session_factory = get_session_factory(postgres_url)
    worker_id = f"sched-e2e-{uuid4()}"
    _register_worker(session_factory, worker_id)
    job = _create_job(session_factory)
    settings = Settings(_env_file=None, worker_job_timeout_seconds=10, scheduler_lease_seconds=30)

    class SelectRegisteredWorker:
        def choose(self, _workers, _loads, _candidate_job=None, _backlogs=None):
            return worker_id

        def predict_runtime_ms(self, _job):
            return 321.5

    scheduler = Scheduler(
        valkey_client,
        session_factory,
        settings,
        policy=SelectRegisteredWorker(),
        batch_size=1,
        job_repository_factory=_scoped_repository_factory([job.id]),
    )
    stream_name = worker_stream_name(worker_id)
    consumer = None

    try:
        assert scheduler.run_once().assigned == 1
        consumer = WorkerStreamConsumer(worker_id, valkey_client, session_factory, settings)
        consumer.start()
        assert consumer.run_once(block_ms=100)
        with session_factory() as session:
            completed = JobService(SqlAlchemyJobRepository(session)).get(job.id)
        assert completed.status is JobStatus.COMPLETED
        assert completed.predicted_ms == 321.5
        assert completed.result == {"limit": 10, "primes": [2, 3, 5, 7]}
        assert valkey_client.xpending(stream_name, WORKER_CONSUMER_GROUP)["pending"] == 0
    finally:
        if consumer is not None:
            consumer.stop()
        valkey_client.delete(stream_name)


def test_scheduler_uses_postgres_advisory_lock_to_enforce_singleton(postgres_url, valkey_client):
    command.upgrade(Config("alembic.ini"), "head")
    session_factory = get_session_factory(postgres_url)
    scheduler = Scheduler(valkey_client, session_factory, Settings(_env_file=None))
    engine = session_factory.kw["bind"]

    stopped = Event()
    stopped.set()
    scheduler.run_forever(stop_event=stopped, poll_seconds=0.01)
    with engine.connect() as connection:
        acquired = connection.scalar(
            text("SELECT pg_try_advisory_lock(:lock_key)"),
            {"lock_key": SCHEDULER_ADVISORY_LOCK_KEY},
        )
        assert acquired
        connection.execute(
            text("SELECT pg_advisory_unlock(:lock_key)"),
            {"lock_key": SCHEDULER_ADVISORY_LOCK_KEY},
        )
        connection.commit()

    with engine.connect() as lock_holder:
        assert lock_holder.scalar(
            text("SELECT pg_try_advisory_lock(:lock_key)"),
            {"lock_key": SCHEDULER_ADVISORY_LOCK_KEY},
        )
        lock_holder.commit()
        with pytest.raises(RuntimeError, match="another NeuralFlow scheduler"):
            scheduler.run_forever(stop_event=stopped, poll_seconds=0.01)
        lock_holder.execute(
            text("SELECT pg_advisory_unlock(:lock_key)"),
            {"lock_key": SCHEDULER_ADVISORY_LOCK_KEY},
        )
        lock_holder.commit()
