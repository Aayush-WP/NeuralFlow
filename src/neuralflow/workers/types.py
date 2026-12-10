"""Worker lifecycle types."""

from enum import StrEnum


class WorkerStatus(StrEnum):
    """Worker-reported lifecycle state."""

    ACTIVE = "active"
    DRAINING = "draining"
    OFFLINE = "offline"
