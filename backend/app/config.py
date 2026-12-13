"""Application settings.

All configuration comes from environment variables, loaded from the ".env"
file in the project root (D:\\bookshelf\\.env). Nothing is hard-coded, so the
same code runs locally and in deployment with different values.

pydantic-settings validates the values at startup: a missing or malformed
variable fails immediately with a clear error instead of at the first query.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL, make_url

# backend/app/config.py -> parents[0]=app, parents[1]=backend, parents[2]=project root
ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",  # .env may hold variables this class does not use
        # Validation errors normally echo the offending input. Here the input
        # is secrets (database URL, signing key), and start-up errors end up
        # in the host's logs, so keep the values out of the message.
        hide_input_in_errors=True,
    )

    # --- Database: two ways to configure it ---
    # 1. Local development: the separate POSTGRES_* values, shared with
    #    docker-compose.yml.
    postgres_user: str | None = None
    postgres_password: str | None = None
    postgres_db: str | None = None
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    # 2. Deployment: one DATABASE_URL, which is what hosted PostgreSQL
    #    providers hand out. When set, it takes priority over POSTGRES_*.
    hosted_database_url: str | None = Field(default=None, validation_alias="DATABASE_URL")

    # --- Production: serve the built React app from this process ---
    # Folder holding the output of "npm run build" (index.html + assets/).
    # Unset in development, where the Vite dev server serves the frontend.
    frontend_dist: Path | None = None

    # --- Authentication ---
    # Key used to sign session tokens. Anyone who knows it can forge a login
    # for any user, so it lives only in .env. The 32-character minimum makes
    # the app refuse to start with the placeholder from .env.example.
    jwt_secret: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 days
    # True in production (HTTPS only). False locally, because the browser
    # would not send a Secure cookie over plain http://localhost.
    cookie_secure: bool = False

    @model_validator(mode="after")
    def _require_a_database(self) -> "Settings":
        has_parts = all((self.postgres_user, self.postgres_password, self.postgres_db))
        if not self.hosted_database_url and not has_parts:
            raise ValueError(
                "database not configured: set DATABASE_URL, or all of "
                "POSTGRES_USER, POSTGRES_PASSWORD and POSTGRES_DB"
            )
        return self

    @property
    def database_url(self) -> URL:
        if self.hosted_database_url:
            # Providers give "postgres://..." or "postgresql://...". Keep
            # everything (host, credentials, ?sslmode=require) and only pin
            # the driver SQLAlchemy should use.
            return make_url(self.hosted_database_url).set(drivername="postgresql+psycopg")
        # URL.create escapes special characters in the password correctly,
        # which manual string formatting does not.
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


@lru_cache
def get_settings() -> Settings:
    """Read and validate settings once, then reuse the same object."""
    return Settings()
