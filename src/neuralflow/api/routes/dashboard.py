"""Read-only browser dashboard for the existing jobs and workers APIs."""

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["dashboard"])
_HTML_PATH = Path(__file__).with_name("dashboard.html")


@router.get("/dashboard", response_class=HTMLResponse, include_in_schema=False)
def dashboard() -> HTMLResponse:
    """Serve the read-only job and worker overview."""

    return HTMLResponse(_HTML_PATH.read_text(encoding="utf-8"))
