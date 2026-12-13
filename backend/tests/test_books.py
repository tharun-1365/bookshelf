"""Shelf CRUD tests, including isolation between two users."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ShelfEntry, User

PASSWORD = "correct horse 42"
DUNE = {"title": "Dune", "author": "Frank Herbert", "rating": 5, "finished_on": "2026-11-02"}


def sign_up(client: TestClient, name: str) -> None:
    """Register a user; the client keeps that user's session cookie."""
    client.cookies.clear()
    response = client.post(
        "/api/auth/register",
        json={"email": f"{name}@example.com", "username": name, "password": PASSWORD},
    )
    assert response.status_code == 201


def switch_to(client: TestClient, name: str) -> None:
    client.cookies.clear()
    response = client.post(
        "/api/auth/login", json={"email": f"{name}@example.com", "password": PASSWORD}
    )
    assert response.status_code == 200


def add_book(client: TestClient, **overrides) -> dict:
    response = client.post("/api/books", json={**DUNE, **overrides})
    assert response.status_code == 201
    return response.json()


# --- authentication required --------------------------------------------------


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/books"),
        ("POST", "/api/books"),
        ("GET", "/api/books/1"),
        ("PATCH", "/api/books/1"),
        ("DELETE", "/api/books/1"),
    ],
)
def test_every_endpoint_requires_a_session(client: TestClient, method: str, path: str):
    response = client.request(method, path, json=DUNE if method in ("POST", "PATCH") else None)

    assert response.status_code == 401


# --- create -------------------------------------------------------------------


def test_create_book(client: TestClient):
    sign_up(client, "alice")

    response = client.post("/api/books", json={**DUNE, "notes": "  Sand.  "})

    assert response.status_code == 201
    body = response.json()
    assert body["id"] > 0
    assert body["title"] == "Dune"
    assert body["author"] == "Frank Herbert"
    assert body["rating"] == 5
    assert body["notes"] == "Sand."  # trimmed
    assert body["finished_on"] == "2026-11-02"
    assert body["created_at"] and body["updated_at"]
    assert "user_id" not in body


def test_create_with_only_required_fields(client: TestClient):
    sign_up(client, "alice")

    response = client.post("/api/books", json={"title": "Emma", "author": "Jane Austen"})

    assert response.status_code == 201
    body = response.json()
    assert body["rating"] is None and body["notes"] is None and body["finished_on"] is None


def test_owner_comes_from_session_not_from_body(client: TestClient, db: Session):
    sign_up(client, "bob")
    sign_up(client, "alice")
    bob_id = db.scalar(select(User.id).where(User.username == "bob"))

    created = client.post("/api/books", json={**DUNE, "user_id": bob_id}).json()

    owner = db.scalar(select(ShelfEntry.user_id).where(ShelfEntry.id == created["id"]))
    alice_id = db.scalar(select(User.id).where(User.username == "alice"))
    assert owner == alice_id


@pytest.mark.parametrize(
    "overrides",
    [
        {"title": ""},
        {"title": "   "},
        {"title": "x" * 301},
        {"author": ""},
        {"author": "x" * 201},
        {"rating": 0},
        {"rating": 6},
        {"rating": 4.5},
        {"finished_on": "not-a-date"},
        {"finished_on": "2026-13-40"},
        {"notes": "x" * 10_001},
    ],
)
def test_create_rejects_invalid_input(client: TestClient, overrides: dict):
    sign_up(client, "alice")

    response = client.post("/api/books", json={**DUNE, **overrides})

    assert response.status_code == 422


def test_create_requires_title_and_author(client: TestClient):
    sign_up(client, "alice")

    assert client.post("/api/books", json={"title": "Dune"}).status_code == 422
    assert client.post("/api/books", json={"author": "Frank Herbert"}).status_code == 422


# --- list ---------------------------------------------------------------------


def test_list_is_empty_for_new_user(client: TestClient):
    sign_up(client, "alice")

    response = client.get("/api/books")

    assert response.status_code == 200
    assert response.json() == {
        "items": [],
        "total": 0,
        "finished_count": 0,
        "reading_count": 0,
        "limit": 20,
        "offset": 0,
    }


def test_list_orders_by_finish_date_desc_with_undated_last(client: TestClient):
    sign_up(client, "alice")
    add_book(client, title="Middle", finished_on="2026-05-01")
    add_book(client, title="Undated", finished_on=None)
    add_book(client, title="Newest", finished_on="2026-12-01")
    add_book(client, title="Oldest", finished_on="2025-01-15")

    titles = [b["title"] for b in client.get("/api/books").json()["items"]]

    assert titles == ["Newest", "Middle", "Oldest", "Undated"]


def test_list_shows_only_own_books(client: TestClient):
    sign_up(client, "alice")
    add_book(client, title="Alice's book")
    sign_up(client, "bob")
    add_book(client, title="Bob's book")

    bob_view = client.get("/api/books").json()
    switch_to(client, "alice")
    alice_view = client.get("/api/books").json()

    assert [b["title"] for b in bob_view["items"]] == ["Bob's book"]
    assert bob_view["total"] == 1
    assert [b["title"] for b in alice_view["items"]] == ["Alice's book"]
    assert alice_view["total"] == 1


def test_list_pagination(client: TestClient):
    sign_up(client, "alice")
    for day in range(1, 6):
        add_book(client, title=f"Book {day}", finished_on=f"2026-01-0{day}")

    page_1 = client.get("/api/books", params={"limit": 2, "offset": 0}).json()
    page_2 = client.get("/api/books", params={"limit": 2, "offset": 2}).json()
    page_3 = client.get("/api/books", params={"limit": 2, "offset": 4}).json()

    assert page_1["total"] == page_2["total"] == page_3["total"] == 5
    assert [b["title"] for b in page_1["items"]] == ["Book 5", "Book 4"]
    assert [b["title"] for b in page_2["items"]] == ["Book 3", "Book 2"]
    assert [b["title"] for b in page_3["items"]] == ["Book 1"]


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"offset": -1}])
def test_list_rejects_bad_paging(client: TestClient, params: dict):
    sign_up(client, "alice")

    assert client.get("/api/books", params=params).status_code == 422


# --- get one ------------------------------------------------------------------


def test_get_own_book(client: TestClient):
    sign_up(client, "alice")
    book = add_book(client)

    response = client.get(f"/api/books/{book['id']}")

    assert response.status_code == 200
    assert response.json() == book


def test_get_missing_book_is_404(client: TestClient):
    sign_up(client, "alice")

    assert client.get("/api/books/999999999").status_code == 404


def test_get_another_users_book_is_404(client: TestClient):
    sign_up(client, "alice")
    book = add_book(client)
    sign_up(client, "bob")

    response = client.get(f"/api/books/{book['id']}")

    assert response.status_code == 404
    assert response.json() == {"detail": "book not found"}


# --- update -------------------------------------------------------------------


def test_patch_changes_only_sent_fields(client: TestClient):
    sign_up(client, "alice")
    book = add_book(client, notes="first thoughts")

    response = client.patch(f"/api/books/{book['id']}", json={"rating": 3})

    assert response.status_code == 200
    body = response.json()
    assert body["rating"] == 3
    assert body["title"] == "Dune"
    assert body["notes"] == "first thoughts"
    assert body["finished_on"] == "2026-11-02"


def test_patch_null_clears_optional_fields(client: TestClient):
    sign_up(client, "alice")
    book = add_book(client, notes="to be removed")

    response = client.patch(
        f"/api/books/{book['id']}", json={"rating": None, "notes": None, "finished_on": None}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["rating"] is None and body["notes"] is None and body["finished_on"] is None
    assert body["title"] == "Dune"


@pytest.mark.parametrize(
    "body", [{"title": None}, {"author": None}, {"title": ""}, {"rating": 9}]
)
def test_patch_rejects_invalid_input(client: TestClient, body: dict):
    sign_up(client, "alice")
    book = add_book(client)

    assert client.patch(f"/api/books/{book['id']}", json=body).status_code == 422
    assert client.get(f"/api/books/{book['id']}").json() == book  # unchanged


def test_patch_another_users_book_is_404_and_changes_nothing(client: TestClient):
    sign_up(client, "alice")
    book = add_book(client)
    sign_up(client, "bob")

    response = client.patch(f"/api/books/{book['id']}", json={"title": "Hacked"})

    assert response.status_code == 404
    switch_to(client, "alice")
    assert client.get(f"/api/books/{book['id']}").json()["title"] == "Dune"


# --- delete -------------------------------------------------------------------


def test_delete_own_book(client: TestClient):
    sign_up(client, "alice")
    book = add_book(client)

    response = client.delete(f"/api/books/{book['id']}")

    assert response.status_code == 204
    assert client.get(f"/api/books/{book['id']}").status_code == 404
    assert client.get("/api/books").json()["total"] == 0


def test_delete_another_users_book_is_404_and_keeps_it(client: TestClient):
    sign_up(client, "alice")
    book = add_book(client)
    sign_up(client, "bob")

    response = client.delete(f"/api/books/{book['id']}")

    assert response.status_code == 404
    switch_to(client, "alice")
    assert client.get(f"/api/books/{book['id']}").status_code == 200


# --- reading status ("Ongoing") -------------------------------------------------


def test_status_defaults_to_finished(client: TestClient):
    sign_up(client, "alice")

    assert add_book(client)["status"] == "finished"


def test_create_a_book_being_read(client: TestClient):
    sign_up(client, "alice")

    response = client.post(
        "/api/books", json={"title": "Emma", "author": "Jane Austen", "status": "reading"}
    )

    assert response.status_code == 201
    assert response.json()["status"] == "reading"
    assert response.json()["finished_on"] is None


def test_reading_book_cannot_be_created_with_a_finish_date(client: TestClient):
    sign_up(client, "alice")

    response = client.post("/api/books", json={**DUNE, "status": "reading"})

    assert response.status_code == 422
    assert client.get("/api/books").json()["total"] == 0


@pytest.mark.parametrize("status", ["paused", "", None, 1])
def test_invalid_status_is_rejected(client: TestClient, status):
    sign_up(client, "alice")

    response = client.post("/api/books", json={**DUNE, "finished_on": None, "status": status})

    assert response.status_code == 422


def test_marking_a_finished_book_as_reading_clears_its_finish_date(client: TestClient):
    sign_up(client, "alice")
    book = add_book(client)  # finished on 2026-11-02

    response = client.patch(f"/api/books/{book['id']}", json={"status": "reading"})

    assert response.status_code == 200
    assert response.json()["status"] == "reading"
    assert response.json()["finished_on"] is None
    assert response.json()["rating"] == 5  # untouched


def test_reading_book_rejects_a_finish_date_until_marked_finished(client: TestClient):
    sign_up(client, "alice")
    book = add_book(client, status="reading", finished_on=None)

    rejected = client.patch(f"/api/books/{book['id']}", json={"finished_on": "2026-12-01"})

    assert rejected.status_code == 422
    assert rejected.json()["detail"][0]["loc"] == ["body", "finished_on"]
    assert client.get(f"/api/books/{book['id']}").json()["finished_on"] is None

    finished = client.patch(
        f"/api/books/{book['id']}", json={"status": "finished", "finished_on": "2026-12-01"}
    )

    assert finished.status_code == 200
    assert finished.json()["status"] == "finished"
    assert finished.json()["finished_on"] == "2026-12-01"


def test_patch_cannot_set_reading_and_a_finish_date_together(client: TestClient):
    sign_up(client, "alice")
    book = add_book(client)

    response = client.patch(
        f"/api/books/{book['id']}", json={"status": "reading", "finished_on": "2026-12-01"}
    )

    assert response.status_code == 422
    assert client.get(f"/api/books/{book['id']}").json() == book  # unchanged


def test_patch_status_null_is_rejected(client: TestClient):
    sign_up(client, "alice")
    book = add_book(client)

    assert client.patch(f"/api/books/{book['id']}", json={"status": None}).status_code == 422


def test_reading_books_come_first_and_counts_are_split(client: TestClient):
    sign_up(client, "alice")
    add_book(client, title="Finished new", finished_on="2026-12-01")
    add_book(client, title="Reading A", status="reading", finished_on=None)
    add_book(client, title="Finished undated", finished_on=None)
    add_book(client, title="Reading B", status="reading", finished_on=None)
    add_book(client, title="Finished old", finished_on="2025-01-01")

    shelf = client.get("/api/books").json()

    assert [b["title"] for b in shelf["items"]] == [
        "Reading B",
        "Reading A",
        "Finished new",
        "Finished old",
        "Finished undated",
    ]
    assert (shelf["total"], shelf["finished_count"], shelf["reading_count"]) == (5, 3, 2)


def test_counts_cover_the_whole_shelf_not_just_the_page(client: TestClient):
    sign_up(client, "alice")
    for n in range(3):
        add_book(client, title=f"Done {n}")
    add_book(client, title="Now", status="reading", finished_on=None)

    page = client.get("/api/books", params={"limit": 1, "offset": 2}).json()

    assert len(page["items"]) == 1
    assert (page["total"], page["finished_count"], page["reading_count"]) == (4, 3, 1)
