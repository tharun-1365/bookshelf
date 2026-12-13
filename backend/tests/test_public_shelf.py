"""Public shelf tests: what a logged-out visitor can and cannot see."""

import pytest
from fastapi.testclient import TestClient

PASSWORD = "correct horse 42"
SECRET_NOTE = "private thoughts that must never be public"


def sign_up(client: TestClient, name: str) -> None:
    client.cookies.clear()
    response = client.post(
        "/api/auth/register",
        json={"email": f"{name}@example.com", "username": name, "password": PASSWORD},
    )
    assert response.status_code == 201


def add_book(client: TestClient, **fields) -> dict:
    body = {"title": "Dune", "author": "Frank Herbert", **fields}
    response = client.post("/api/books", json=body)
    assert response.status_code == 201
    return response.json()


def as_visitor(client: TestClient) -> TestClient:
    client.cookies.clear()
    return client


# --- visibility ---------------------------------------------------------------


def test_visitor_sees_public_shelf_without_logging_in(client: TestClient):
    sign_up(client, "alice")
    add_book(client, rating=5, finished_on="2026-11-02", notes=SECRET_NOTE)

    response = as_visitor(client).get("/api/users/alice/shelf")

    assert response.status_code == 200
    body = response.json()
    assert body["username"] == "alice"
    assert body["total"] == 1
    assert body["items"][0]["title"] == "Dune"
    assert body["items"][0]["author"] == "Frank Herbert"
    assert body["items"][0]["rating"] == 5
    assert body["items"][0]["finished_on"] == "2026-11-02"


def test_public_shelf_never_exposes_private_fields(client: TestClient):
    sign_up(client, "alice")
    add_book(client, notes=SECRET_NOTE)

    response = as_visitor(client).get("/api/users/alice/shelf")

    assert set(response.json()) == {
        "username",
        "items",
        "total",
        "finished_count",
        "reading_count",
        "limit",
        "offset",
    }
    assert set(response.json()["items"][0]) == {
        "id",
        "title",
        "author",
        "status",
        "rating",
        "finished_on",
    }
    raw = response.text
    assert SECRET_NOTE not in raw
    assert "alice@example.com" not in raw
    assert "password" not in raw


def test_public_shelf_of_user_with_no_books_is_empty_not_404(client: TestClient):
    sign_up(client, "alice")

    response = as_visitor(client).get("/api/users/alice/shelf")

    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["total"] == 0


def test_unknown_user_is_404(client: TestClient):
    response = client.get("/api/users/nobody_here/shelf")

    assert response.status_code == 404
    assert response.json() == {"detail": "shelf not found"}


def test_username_in_url_is_case_insensitive(client: TestClient):
    sign_up(client, "alice")
    add_book(client)

    assert as_visitor(client).get("/api/users/ALICE/shelf").status_code == 200


def test_public_shelf_shows_only_that_users_books(client: TestClient):
    sign_up(client, "alice")
    add_book(client, title="Alice's book")
    sign_up(client, "bob")
    add_book(client, title="Bob's book")

    alice = as_visitor(client).get("/api/users/alice/shelf").json()

    assert [b["title"] for b in alice["items"]] == ["Alice's book"]


def test_public_shelf_shows_reading_books_first_with_split_counts(client: TestClient):
    sign_up(client, "alice")
    add_book(client, title="Done", finished_on="2026-11-02")
    add_book(client, title="In progress", status="reading")

    shelf = as_visitor(client).get("/api/users/alice/shelf").json()

    assert [(b["title"], b["status"]) for b in shelf["items"]] == [
        ("In progress", "reading"),
        ("Done", "finished"),
    ]
    assert (shelf["total"], shelf["finished_count"], shelf["reading_count"]) == (2, 1, 1)


# --- ordering and paging ------------------------------------------------------


def test_public_shelf_order_and_paging(client: TestClient):
    sign_up(client, "alice")
    add_book(client, title="Oldest", finished_on="2025-01-15")
    add_book(client, title="Undated")
    add_book(client, title="Newest", finished_on="2026-12-01")
    visitor = as_visitor(client)

    everything = visitor.get("/api/users/alice/shelf").json()
    page_2 = visitor.get("/api/users/alice/shelf", params={"limit": 2, "offset": 2}).json()

    assert [b["title"] for b in everything["items"]] == ["Newest", "Oldest", "Undated"]
    assert page_2["total"] == 3
    assert [b["title"] for b in page_2["items"]] == ["Undated"]


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"offset": -1}])
def test_public_shelf_rejects_bad_paging(client: TestClient, params: dict):
    sign_up(client, "alice")

    assert as_visitor(client).get("/api/users/alice/shelf", params=params).status_code == 422


# --- the visibility switch ----------------------------------------------------


def test_changing_visibility_requires_a_session(client: TestClient):
    assert client.patch("/api/auth/me", json={"shelf_public": False}).status_code == 401


def test_hidden_shelf_is_404_for_everyone_and_can_be_reopened(client: TestClient):
    sign_up(client, "alice")
    add_book(client)

    hidden = client.patch("/api/auth/me", json={"shelf_public": False})

    assert hidden.status_code == 200
    assert hidden.json()["shelf_public"] is False
    # Same answer as an unknown user, whether logged in or not.
    assert client.get("/api/users/alice/shelf").status_code == 404
    session = client.cookies.get("access_token")
    assert as_visitor(client).get("/api/users/alice/shelf").json() == {"detail": "shelf not found"}

    # The owner still has the private view of their own books.
    client.cookies.set("access_token", session)
    assert client.get("/api/books").json()["total"] == 1

    reopened = client.patch("/api/auth/me", json={"shelf_public": True})
    assert reopened.json()["shelf_public"] is True
    assert as_visitor(client).get("/api/users/alice/shelf").status_code == 200


def test_visibility_switch_rejects_invalid_body(client: TestClient):
    sign_up(client, "alice")

    assert client.patch("/api/auth/me", json={}).status_code == 422
    assert client.patch("/api/auth/me", json={"shelf_public": "maybe"}).status_code == 422


def test_one_user_cannot_change_anothers_visibility(client: TestClient):
    sign_up(client, "alice")
    sign_up(client, "bob")

    client.patch("/api/auth/me", json={"shelf_public": False})  # bob hides his own

    visitor = as_visitor(client)
    assert visitor.get("/api/users/alice/shelf").status_code == 200
    assert visitor.get("/api/users/bob/shelf").status_code == 404
