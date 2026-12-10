"""Application configuration."""

from functools import lru_cache

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables and ``.env``."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="NEURALFLOW_",
        extra="ignore",
    )

    app_name: str = Field(default="NeuralFlow", min_length=1)
    environment: str = Field(default="development", min_length=1)
    debug: bool = False
    database_url_override: str | None = Field(
        default=None,
        validation_alias=AliasChoices("NEURALFLOW_DATABASE_URL", "database_url"),
    )
    postgres_user: str = Field(
        default="neuralflow",
        validation_alias=AliasChoices("POSTGRES_USER", "NEURALFLOW_POSTGRES_USER"),
    )
    postgres_password: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("POSTGRES_PASSWORD", "NEURALFLOW_POSTGRES_PASSWORD"),
    )
    postgres_database: str = Field(
        default="neuralflow",
        validation_alias=AliasChoices("POSTGRES_DB", "NEURALFLOW_POSTGRES_DATABASE"),
    )
    postgres_port: int = Field(
        default=5432,
        validation_alias=AliasChoices("POSTGRES_PORT", "NEURALFLOW_POSTGRES_PORT"),
        ge=1,
        le=65535,
    )
    valkey_url: str = Field(
        default="redis://127.0.0.1:6379/0",
        min_length=1,
    )
    worker_heartbeat_timeout_seconds: int = Field(default=30, ge=1, le=3600)
    worker_job_timeout_seconds: int = Field(default=60, ge=1, le=3600)
    scheduler_lease_seconds: int = Field(default=180, ge=1, le=10800)

    @property
    def database_url(self) -> str:
        """Return the configured PostgreSQL URL without exposing its password."""

        if self.database_url_override:
            return self.database_url_override

        url = URL.create(
            drivername="postgresql+psycopg",
            username=self.postgres_user,
            password=(
                self.postgres_password.get_secret_value()
                if self.postgres_password is not None
                else None
            ),
            host="127.0.0.1",
            port=self.postgres_port,
            database=self.postgres_database,
        )
        return url.render_as_string(hide_password=False)


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance."""

    return Settings()
