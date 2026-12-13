"""Integration test: needs the PostgreSQL container running."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_reports_api_and_database_ok():
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_liveness_does_not_touch_the_database():
    # Replace the database dependency with one that fails if it is ever used.
    from app.db import get_db

    def exploding_db():
        raise AssertionError("liveness must not open a database session")

    app.dependency_overrides[get_db] = exploding_db
    try:
        response = client.get("/api/live")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
