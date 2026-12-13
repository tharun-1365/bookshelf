"""Auth endpoint tests, through real HTTP requests against the real database."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.deps import ACCESS_TOKEN_COOKIE
from app.models import User
from app.security import create_access_token

VALID = {"email": "reader@example.com", "username": "reader_1", "password": "correct horse 42"}


def register(client: TestClient, **overrides):
    return client.post("/api/auth/register", json={**VALID, **overrides})


# --- register ---------------------------------------------------------------


def test_register_creates_user_and_logs_in(client: TestClient, db: Session):
    response = register(client)

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "reader@example.com"
    assert body["username"] == "reader_1"
    assert body["shelf_public"] is True
    assert "password" not in body and "password_hash" not in body

    set_cookie = response.headers["set-cookie"]
    assert set_cookie.startswith(f"{ACCESS_TOKEN_COOKIE}=")
    assert "HttpOnly" in set_cookie
    assert "SameSite=lax" in set_cookie

    # The session cookie from registration already authenticates the client.
    assert client.get("/api/auth/me").json()["username"] == "reader_1"

    stored = db.scalars(select(User).where(User.email == "reader@example.com")).one()
    assert stored.password_hash.startswith("$argon2id$")
    assert VALID["password"] not in stored.password_hash


def test_register_normalises_email_and_username(client: TestClient):
    response = register(client, email="Reader@Example.COM", username="  Reader_1 ")

    assert response.status_code == 201
    assert response.json()["email"] == "reader@example.com"
    assert response.json()["username"] == "reader_1"


def test_register_duplicate_email_conflicts(client: TestClient):
    register(client)

    response = register(client, username="someone_else")

    assert response.status_code == 409
    assert response.json()["detail"] == "email already registered"


def test_register_duplicate_username_conflicts(client: TestClient):
    register(client)

    response = register(client, email="other@example.com")

    assert response.status_code == 409
    assert response.json()["detail"] == "username already taken"


@pytest.mark.parametrize(
    "overrides",
    [
        {"email": "not-an-email"},
        {"username": "ab"},
        {"username": "has space"},
        {"username": "semi;colon"},
        {"password": "short"},
        {"password": "x" * 129},
    ],
)
def test_register_rejects_invalid_input(client: TestClient, overrides: dict):
    response = register(client, **overrides)

    assert response.status_code == 422


# --- login ------------------------------------------------------------------


def test_login_with_correct_password(client: TestClient):
    register(client)
    client.cookies.clear()

    response = client.post(
        "/api/auth/login", json={"email": "READER@example.com", "password": VALID["password"]}
    )

    assert response.status_code == 200
    assert response.json()["username"] == "reader_1"
    assert client.get("/api/auth/me").status_code == 200


def test_login_wrong_password_and_unknown_email_look_identical(client: TestClient):
    register(client)
    client.cookies.clear()

    wrong_password = client.post(
        "/api/auth/login", json={"email": VALID["email"], "password": "wrong password"}
    )
    unknown_email = client.post(
        "/api/auth/login", json={"email": "nobody@example.com", "password": "wrong password"}
    )

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json() == {"detail": "invalid email or password"}
    assert "set-cookie" not in wrong_password.headers
    assert client.get("/api/auth/me").status_code == 401


# --- me / session -----------------------------------------------------------


def test_me_requires_a_session(client: TestClient):
    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_me_rejects_tampered_token(client: TestClient):
    register(client)
    token = client.cookies.get(ACCESS_TOKEN_COOKIE)
    client.cookies.clear()
    client.cookies.set(ACCESS_TOKEN_COOKIE, token[:-2] + ("aa" if token[-2:] != "aa" else "bb"))

    assert client.get("/api/auth/me").status_code == 401


def test_me_rejects_token_signed_with_another_key(client: TestClient):
    register(client)
    forged = jwt.encode(
        {"sub": "1", "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
        "an-attacker-key-that-is-not-the-server-key",
        algorithm="HS256",
    )
    client.cookies.clear()
    client.cookies.set(ACCESS_TOKEN_COOKIE, forged)

    assert client.get("/api/auth/me").status_code == 401


def test_me_rejects_expired_token(client: TestClient, db: Session):
    register(client)
    user = db.scalars(select(User)).first()
    settings = get_settings()
    expired = jwt.encode(
        {"sub": str(user.id), "exp": datetime.now(timezone.utc) - timedelta(seconds=1)},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    client.cookies.clear()
    client.cookies.set(ACCESS_TOKEN_COOKIE, expired)

    assert client.get("/api/auth/me").status_code == 401


def test_me_rejects_token_of_deleted_user(client: TestClient, db: Session):
    register(client)
    user = db.scalars(select(User).where(User.email == VALID["email"])).one()
    token = create_access_token(user.id)
    db.delete(user)
    db.commit()
    client.cookies.clear()
    client.cookies.set(ACCESS_TOKEN_COOKIE, token)

    assert client.get("/api/auth/me").status_code == 401


# --- logout -----------------------------------------------------------------


def test_logout_clears_the_session(client: TestClient):
    register(client)
    assert client.get("/api/auth/me").status_code == 200

    response = client.post("/api/auth/logout")

    assert response.status_code == 204
    assert client.get("/api/auth/me").status_code == 401
