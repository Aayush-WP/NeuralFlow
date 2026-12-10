"""Job REST endpoints."""

# FastAPI uses dependency/query declarations in function defaults by design.
# ruff's B008 rule is not applicable to these framework-managed values.
# ruff: noqa: B008

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from neuralflow.api.dependencies import get_job_service
from neuralflow.api.schemas.jobs import JobResponse
from neuralflow.jobs.errors import ConcurrentUpdate, InvalidTransition
from neuralflow.jobs.service import JobNotFound, JobService
from neuralflow.jobs.types import JobStatus
from neuralflow.jobs.validation import JobSubmission

router = APIRouter(prefix="/v1/jobs", tags=["jobs"])


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    submission: JobSubmission,
    service: JobService = Depends(get_job_service),
) -> JobResponse:
    """Create a validated job in the queued state."""

    return service.create(submission)


@router.get("/{job_id}", response_model=JobResponse)
def get_job(job_id: UUID, service: JobService = Depends(get_job_service)) -> JobResponse:
    """Return one job by UUID."""

    try:
        return service.get(job_id)
    except JobNotFound as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="job not found") from exc


@router.get("", response_model=list[JobResponse])
def list_jobs(
    status_filter: JobStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=100),
    service: JobService = Depends(get_job_service),
) -> list[JobResponse]:
    """List the newest jobs first, with an optional status filter."""

    return list(service.list(status_filter, limit))


@router.post("/{job_id}/cancel", response_model=JobResponse)
def cancel_job(job_id: UUID, service: JobService = Depends(get_job_service)) -> JobResponse:
    """Cancel a non-terminal job."""

    try:
        return service.cancel(job_id)
    except JobNotFound as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="job not found") from exc
    except (ConcurrentUpdate, InvalidTransition) as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
