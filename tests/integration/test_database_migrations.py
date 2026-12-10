import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

pytestmark = pytest.mark.integration


def test_database_migrations_reach_head(postgres_url):
    config = Config("alembic.ini")
    command.upgrade(config, "head")

    engine = create_engine(postgres_url)
    try:
        with engine.connect() as connection:
            assert connection.execute(text("SELECT 1")).scalar_one() == 1
            assert inspect(connection).has_table("alembic_version")
            assert inspect(connection).has_table("workers")
    finally:
        engine.dispose()
