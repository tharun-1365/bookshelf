"""Settings: the two ways of configuring the database."""

import pytest
from pydantic import ValidationError

from app.config import Settings

SECRET = "x" * 40


def make(**env) -> Settings:
    # _env_file=None: ignore the developer's real .env, use only these values.
    return Settings(_env_file=None, jwt_secret=SECRET, **env)


def test_local_parts_build_the_url():
    url = make(postgres_user="u", postgres_password="p@ss/word", postgres_db="d").database_url

    assert url.drivername == "postgresql+psycopg"
    assert (url.username, url.password, url.host, url.port, url.database) == (
        "u",
        "p@ss/word",
        "localhost",
        5432,
        "d",
    )


@pytest.mark.parametrize("scheme", ["postgres", "postgresql"])
def test_hosted_database_url_is_used_as_given(scheme: str):
    hosted = f"{scheme}://owner:s3cret@ep-example.aws.neon.tech/shelf?sslmode=require"

    url = make(DATABASE_URL=hosted).database_url

    assert url.drivername == "postgresql+psycopg"
    assert url.host == "ep-example.aws.neon.tech"
    assert url.database == "shelf"
    assert url.password == "s3cret"
    assert url.query["sslmode"] == "require"


def test_database_url_wins_over_local_parts():
    url = make(
        DATABASE_URL="postgresql://a:b@remote/db",
        postgres_user="u",
        postgres_password="p",
        postgres_db="d",
    ).database_url

    assert url.host == "remote"


def test_no_database_configuration_is_rejected(monkeypatch: pytest.MonkeyPatch):
    for name in ("DATABASE_URL", "POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB"):
        monkeypatch.delenv(name, raising=False)

    with pytest.raises(ValidationError, match="database not configured"):
        make()


def test_validation_errors_do_not_echo_secret_values():
    secret_url = "postgresql://owner:TOP-SECRET-PASSWORD@db.example/shelf"

    with pytest.raises(ValidationError) as failure:
        Settings(_env_file=None, DATABASE_URL=secret_url, jwt_secret="too-short")

    assert "TOP-SECRET-PASSWORD" not in str(failure.value)
    assert "too-short" not in str(failure.value)
