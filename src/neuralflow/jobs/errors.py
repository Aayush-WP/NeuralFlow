"""Errors raised by job domain operations."""


class InvalidTransition(ValueError):
    """Raised when a job event is not valid for its current state."""


class StaleAttempt(ValueError):
    """Raised when an operation refers to an older attempt number."""


class ConcurrentUpdate(RuntimeError):
    """Raised when compare-and-set persistence detects a newer job state."""
