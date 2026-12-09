"""Process liveness and dependency readiness endpoints."""

from collections.abc import Callable

from fastapi import APIRouter, HTTPException, Request, status

router = APIRouter()


@router.get("/healthz")
def healthz() -> dict[str, str]:
    """Report that the HTTP process is serving requests."""

    return {"status": "ok"}


@router.get("/readyz")
def readyz(request: Request) -> dict[str, str]:
    """Report whether configured application dependencies are ready."""

    readiness_check: Callable[[], bool] | None = getattr(
        request.app.state,
        "readiness_check",
        None,
    )
    if readiness_check is None or not readiness_check():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="dependencies are not ready",
        )
    return {"status": "ok"}
