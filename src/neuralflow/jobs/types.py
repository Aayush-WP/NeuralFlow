"""Shared job domain enumerations."""

from enum import StrEnum


class JobType(StrEnum):
    """Supported MVP job types."""

    MATRIX_MULTIPLICATION = "matrix_multiplication"
    PRIME_SIEVE = "prime_sieve"
    SORTING = "sorting"


class JobStatus(StrEnum):
    """States in the job lifecycle."""

    QUEUED = "queued"
    ASSIGNED = "assigned"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AttemptOutcome(StrEnum):
    """Terminal outcomes recorded for a job attempt."""

    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"
    CANCELLED = "cancelled"
