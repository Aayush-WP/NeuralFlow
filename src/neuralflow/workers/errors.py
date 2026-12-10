"""Worker lifecycle errors."""


class WorkerNotFound(LookupError):
    """Raised when a worker identity is not registered."""


class WorkerAlreadyRegistered(ValueError):
    """Raised when a registration reuses an existing worker identity."""
