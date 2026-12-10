"""Worker persistence operations."""

from collections.abc import Sequence

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from neuralflow.db.models.workers import WorkerModel
from neuralflow.workers.errors import WorkerAlreadyRegistered, WorkerNotFound
from neuralflow.workers.models import Worker
from neuralflow.workers.types import WorkerStatus


class SqlAlchemyWorkerRepository:
    """Repository translating between worker domain objects and SQLAlchemy records."""

    def __init__(self, session: Session):
        self.session = session

    def register(self, worker: Worker) -> Worker:
        """Insert a new worker identity."""

        model = WorkerModel(worker_id=worker.worker_id, status=worker.status.value)
        try:
            self.session.add(model)
            self.session.commit()
            self.session.refresh(model)
        except IntegrityError as exc:
            self.session.rollback()
            raise WorkerAlreadyRegistered(worker.worker_id) from exc
        except Exception:
            self.session.rollback()
            raise
        return _to_domain(model)

    def get(self, worker_id: str) -> Worker | None:
        model = self.session.get(WorkerModel, worker_id)
        return _to_domain(model) if model is not None else None

    def list(self) -> Sequence[Worker]:
        statement = select(WorkerModel).order_by(WorkerModel.created_at, WorkerModel.worker_id)
        return [_to_domain(model) for model in self.session.scalars(statement).all()]

    def heartbeat(self, worker_id: str) -> Worker:
        """Persist a server-timestamped heartbeat without changing reported status."""

        return self._update(worker_id, last_heartbeat=func.now(), updated_at=func.now())

    def set_status(self, worker_id: str, status: WorkerStatus) -> Worker:
        """Persist a worker-reported lifecycle status."""

        return self._update(
            worker_id,
            status=status.value,
            updated_at=func.now(),
        )

    def _update(self, worker_id: str, **values) -> Worker:
        try:
            result = self.session.execute(
                update(WorkerModel).where(WorkerModel.worker_id == worker_id).values(**values)
            )
            if result.rowcount != 1:
                self.session.rollback()
                raise WorkerNotFound(worker_id)
            self.session.commit()
            self.session.expire_all()
            worker = self.get(worker_id)
            if worker is None:
                raise WorkerNotFound(worker_id)
            return worker
        except Exception:
            self.session.rollback()
            raise


def _to_domain(model: WorkerModel) -> Worker:
    return Worker(
        worker_id=model.worker_id,
        status=WorkerStatus(model.status),
        last_heartbeat=model.last_heartbeat,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )
