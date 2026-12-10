import pytest
from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from neuralflow.config import get_settings


@pytest.fixture(scope="session")
def postgres_url():
    settings = get_settings()
    engine = create_engine(settings.database_url, connect_args={"connect_timeout": 2})
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        pytest.skip("PostgreSQL service is unavailable")
    finally:
        engine.dispose()
    return settings.database_url


@pytest.fixture(scope="session")
def valkey_client():
    """Connect to the configured Valkey service or skip integration coverage."""

    settings = get_settings()
    client = Redis.from_url(settings.valkey_url, decode_responses=True)
    try:
        client.ping()
    except RedisError:
        client.close()
        pytest.skip("Valkey service is unavailable")
    yield client
    client.close()
