"""Schema tests: the constraints are enforced by PostgreSQL itself.

Requires the migration to be applied first:  alembic upgrade head
"""

from datetime import date

import pytest
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.orm import Session

from app.db import engine
from app.models import ShelfEntry, User


def make_user(**overrides) -> User:
    fields = {
        "email": "reader@example.com",
        "username": "reader_1",
        "password_hash": "not-a-real-hash",
    }
    fields.update(overrides)
    return User(**fields)


def test_tables_exist():
    tables = set(inspect(engine).get_table_names())

    assert {"users", "shelf_entries"} <= tables


def test_user_and_entry_round_trip_with_defaults(db: Session):
    user = make_user()
    user.shelf_entries.append(
        ShelfEntry(title="Dune", author="Frank Herbert", rating=5, finished_on=date(2026, 11, 2))
    )
    db.add(user)
    db.commit()

    stored = db.scalars(select(User).where(User.username == "reader_1")).one()
    assert stored.id is not None
    assert stored.shelf_public is True  # server default
    assert stored.created_at.tzinfo is not None  # timestamptz
    assert [e.title for e in stored.shelf_entries] == ["Dune"]


def test_duplicate_email_rejected(db: Session):
    db.add(make_user())
    db.commit()

    db.add(make_user(username="someone_else"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_duplicate_username_rejected(db: Session):
    db.add(make_user())
    db.commit()

    db.add(make_user(email="other@example.com"))
    with pytest.raises(IntegrityError):
        db.commit()


@pytest.mark.parametrize("username", ["ab", "Has Space", "UPPER", "semi;colon"])
def test_invalid_username_rejected(db: Session, username: str):
    db.add(make_user(username=username))
    with pytest.raises(IntegrityError):
        db.commit()


def test_overlong_username_rejected(db: Session):
    # 31 characters exceeds VARCHAR(30): PostgreSQL raises a data error
    # (string too long) before the CHECK constraint is even evaluated.
    db.add(make_user(username="x" * 31))
    with pytest.raises(DataError):
        db.commit()


def test_uppercase_email_rejected(db: Session):
    db.add(make_user(email="Reader@Example.com"))
    with pytest.raises(IntegrityError):
        db.commit()


@pytest.mark.parametrize("rating", [0, 6, -1])
def test_out_of_range_rating_rejected(db: Session, rating: int):
    user = make_user()
    user.shelf_entries.append(ShelfEntry(title="T", author="A", rating=rating))
    db.add(user)
    with pytest.raises(IntegrityError):
        db.commit()


def test_unrated_entry_allowed(db: Session):
    user = make_user()
    user.shelf_entries.append(ShelfEntry(title="T", author="A"))
    db.add(user)
    db.commit()

    assert user.shelf_entries[0].rating is None


def test_deleting_user_cascades_to_entries(db: Session):
    user = make_user()
    user.shelf_entries.append(ShelfEntry(title="T", author="A"))
    db.add(user)
    db.commit()

    # Raw SQL on purpose: proves the database's ON DELETE CASCADE works,
    # independent of the ORM.
    user_id = user.id
    db.execute(text("DELETE FROM users WHERE id = :id"), {"id": user_id})

    remaining = db.execute(
        text("SELECT count(*) FROM shelf_entries WHERE user_id = :id"), {"id": user_id}
    ).scalar_one()
    assert remaining == 0
