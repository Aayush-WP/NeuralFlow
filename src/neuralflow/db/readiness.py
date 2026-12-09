"""Database dependency readiness checks."""

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from neuralflow.config import Settings
from neuralflow.db.engine import get_engine


def database_is_ready(database_url: str) -> bool:
    """Return whether PostgreSQL accepts a trivial query."""

    try:
        with get_engine(database_url).connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return False
    return True


def make_database_readiness_check(settings: Settings):
    """Create the readiness callback used by the HTTP application."""

    return lambda: database_is_ready(settings.database_url)
