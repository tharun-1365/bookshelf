"""Application settings.

All configuration comes from environment variables, loaded from the ".env"
file in the project root (D:\\bookshelf\\.env). Nothing is hard-coded, so the
same code runs locally and in deployment with different values.

pydantic-settings validates the values at startup: a missing or malformed
variable fails immediately with a clear error instead of at the first query.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

# backend/app/config.py -> parents[0]=app, parents[1]=backend, parents[2]=project root
ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",  # .env may hold variables this class does not use
    )

    # Required: no defaults, so startup fails if .env is missing.
    postgres_user: str
    postgres_password: str
    postgres_db: str

    postgres_host: str = "localhost"
    postgres_port: int = 5432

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

    @property
    def database_url(self) -> URL:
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
