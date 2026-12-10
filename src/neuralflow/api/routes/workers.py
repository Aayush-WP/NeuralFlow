"""Worker registration and lifecycle endpoints."""

# FastAPI uses dependency declarations in function defaults by design.
# ruff's B008 rule is not applicable to these framework-managed values.
# ruff: noqa: B008

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status

from neuralflow.api.dependencies import get_worker_service
from neuralflow.api.schemas.workers import (
    WorkerId,
    WorkerRegistration,
    WorkerResponse,
    WorkerStatusUpdate,
)
from neuralflow.workers.errors import WorkerAlreadyRegistered, WorkerNotFound
from neuralflow.workers.models import Worker
from neuralflow.workers.service import WorkerService

router = APIRouter(prefix="/v1/workers", tags=["workers"])


@router.post("", response_model=WorkerResponse, status_code=status.HTTP_201_CREATED)
def register_worker(
    request: WorkerRegistration,
    service: WorkerService = Depends(get_worker_service),
) -> WorkerResponse:
    """Register a unique worker identity as active."""

    try:
        return _response(service.register(request.worker_id), service)
    except WorkerAlreadyRegistered as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="worker already registered"
        ) from exc


@router.get("", response_model=list[WorkerResponse])
def list_workers(service: WorkerService = Depends(get_worker_service)) -> list[WorkerResponse]:
    """List persisted workers and their current availability."""

    return [_response(worker, service) for worker in service.list()]


@router.post("/{worker_id}/heartbeat", response_model=WorkerResponse)
def heartbeat_worker(
    worker_id: WorkerId,
    service: WorkerService = Depends(get_worker_service),
) -> WorkerResponse:
    """Record a server-timestamped worker heartbeat."""

    try:
        return _response(service.heartbeat(worker_id), service)
    except WorkerNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="worker not found"
        ) from exc


@router.patch("/{worker_id}/status", response_model=WorkerResponse)
def update_worker_status(
    worker_id: WorkerId,
    request: WorkerStatusUpdate,
    service: WorkerService = Depends(get_worker_service),
) -> WorkerResponse:
    """Update the worker's active, draining, or offline state."""

    try:
        return _response(service.set_status(worker_id, request.status), service)
    except WorkerNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="worker not found"
        ) from exc


def _response(worker: Worker, service: WorkerService) -> WorkerResponse:
    return WorkerResponse(
        worker_id=worker.worker_id,
        status=worker.status,
        last_heartbeat=worker.last_heartbeat,
        created_at=worker.created_at,
        updated_at=worker.updated_at,
        available=service.is_available(worker, now=datetime.now(UTC)),
    )
