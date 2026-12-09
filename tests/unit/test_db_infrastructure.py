from neuralflow.config import Settings
from neuralflow.db.engine import get_engine
from neuralflow.db.session import get_session_factory


def test_settings_build_database_url_from_compose_variables(monkeypatch):
    monkeypatch.setenv("POSTGRES_USER", "test-user")
    monkeypatch.setenv("POSTGRES_PASSWORD", "test-password")
    monkeypatch.setenv("POSTGRES_DB", "test-db")
    monkeypatch.setenv("POSTGRES_PORT", "55432")

    settings = Settings(_env_file=None)

    assert settings.database_url == (
        "postgresql+psycopg://test-user:test-password@127.0.0.1:55432/test-db"
    )


def test_engine_is_cached_per_database_url():
    get_engine.cache_clear()

    first = get_engine("sqlite+pysqlite:///:memory:")
    second = get_engine("sqlite+pysqlite:///:memory:")

    assert first is second


def test_session_factory_is_bound_to_engine():
    get_engine.cache_clear()
    get_session_factory.cache_clear()

    factory = get_session_factory("sqlite+pysqlite:///:memory:")

    assert factory.kw["bind"] is get_engine("sqlite+pysqlite:///:memory:")
