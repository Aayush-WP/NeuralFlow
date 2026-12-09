"""SQLAlchemy session factory and FastAPI dependency."""

from collections.abc import Generator
from functools import lru_cache

from sqlalchemy.orm import Session, sessionmaker

from neuralflow.config import get_settings
from neuralflow.db.engine import get_engine


@lru_cache
def get_session_factory(database_url: str) -> sessionmaker[Session]:
    """Return a session factory bound to the database URL."""

    return sessionmaker(bind=get_engine(database_url), class_=Session, expire_on_commit=False)


def get_session() -> Generator[Session, None, None]:
    """Yield one database session for an application request."""

    session = get_session_factory(get_settings().database_url)()
    try:
        yield session
    finally:
        session.close()
