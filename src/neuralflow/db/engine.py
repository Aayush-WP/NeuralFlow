"""SQLAlchemy engine construction."""

from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine


@lru_cache
def get_engine(database_url: str) -> Engine:
    """Return one process-local engine for a database URL."""

    connect_args = {"connect_timeout": 2} if database_url.startswith("postgresql") else {}
    return create_engine(database_url, pool_pre_ping=True, connect_args=connect_args)
