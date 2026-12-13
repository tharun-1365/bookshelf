"""Shared test fixtures.

Tests run against the real PostgreSQL database, but every test is wrapped in
an outer transaction that is rolled back at the end. Nothing a test writes is
ever committed, so tests cannot pollute the development data or each other.
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db import engine, get_db
from app.main import app


@pytest.fixture
def db() -> Iterator[Session]:
    connection = engine.connect()
    outer_transaction = connection.begin()
    # "create_savepoint": session.commit()/rollback() inside the test only
    # affect a SAVEPOINT, never the outer transaction.
    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        expire_on_commit=False,
    )
    try:
        yield session
    finally:
        session.close()
        outer_transaction.rollback()
        connection.close()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    """HTTP client whose requests use the same rolled-back session as the test."""

    def override_get_db() -> Iterator[Session]:
        yield db

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
