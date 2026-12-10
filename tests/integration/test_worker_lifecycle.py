from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text, update

from neuralflow.db.models.workers import WorkerModel
from neuralflow.db.repositories.workers import SqlAlchemyWorkerRepository
from neuralflow.db.session import get_session_factory
from neuralflow.workers.errors import WorkerAlreadyRegistered
from neuralflow.workers.service import WorkerService
from neuralflow.workers.types import WorkerStatus

pytestmark = pytest.mark.integration


def test_worker_registration_lifecycle_and_heartbeat_availability(postgres_url):
    command.upgrade(Config("alembic.ini"), "head")
    session_factory = get_session_factory(postgres_url)

    with session_factory() as session:
        service = WorkerService(SqlAlchemyWorkerRepository(session), heartbeat_timeout_seconds=30)
        worker = service.register(f"integration-worker-{uuid4()}")

        assert worker.status is WorkerStatus.ACTIVE
        assert service.is_available(worker)
        with pytest.raises(WorkerAlreadyRegistered):
            service.register(worker.worker_id)

        draining = service.set_status(worker.worker_id, WorkerStatus.DRAINING)
        assert not service.is_available(draining)

        active = service.set_status(worker.worker_id, WorkerStatus.ACTIVE)
        heartbeat = service.heartbeat(worker.worker_id)
        assert heartbeat.last_heartbeat >= active.last_heartbeat
        assert service.is_available(heartbeat)

        session.execute(
            update(WorkerModel)
            .where(WorkerModel.worker_id == worker.worker_id)
            .values(last_heartbeat=text("now() - interval '1 minute'"))
        )
        session.commit()
        session.expire_all()
        stale = service.repository.get(worker.worker_id)
        assert stale is not None
        assert not service.is_available(stale)

        offline = service.set_status(worker.worker_id, WorkerStatus.OFFLINE)
        assert not service.is_available(offline)
