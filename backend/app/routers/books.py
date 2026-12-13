"""The logged-in user's own shelf: list, add, read, edit, delete.

Authorization rule for this whole router: every query is scoped to
current_user.id. An entry that belongs to someone else is indistinguishable
from one that does not exist (404), so ids cannot be probed.
"""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.deps import CurrentUser, DbSession
from app.models import ShelfEntry
from app.schemas.book import READING_WITH_DATE, BookCreate, BookOut, BookPage, BookUpdate
from app.shelf import READING, load_shelf

router = APIRouter(prefix="/books", tags=["books"])


def _get_own_entry(db: DbSession, user_id: int, entry_id: int) -> ShelfEntry:
    entry = db.scalar(
        select(ShelfEntry).where(ShelfEntry.id == entry_id, ShelfEntry.user_id == user_id)
    )
    if entry is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="book not found")
    return entry


@router.get("", response_model=BookPage)
def list_books(
    current_user: CurrentUser,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> BookPage:
    shelf = load_shelf(db, current_user.id, limit, offset)
    return BookPage(
        items=shelf.items,
        total=shelf.total,
        finished_count=shelf.finished_count,
        reading_count=shelf.reading_count,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=BookOut, status_code=status.HTTP_201_CREATED)
def create_book(body: BookCreate, current_user: CurrentUser, db: DbSession) -> ShelfEntry:
    # The owner comes from the session, never from the request body.
    entry = ShelfEntry(user_id=current_user.id, **body.model_dump())
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


@router.get("/{entry_id}", response_model=BookOut)
def get_book(entry_id: int, current_user: CurrentUser, db: DbSession) -> ShelfEntry:
    return _get_own_entry(db, current_user.id, entry_id)


@router.patch("/{entry_id}", response_model=BookOut)
def update_book(
    entry_id: int, body: BookUpdate, current_user: CurrentUser, db: DbSession
) -> ShelfEntry:
    entry = _get_own_entry(db, current_user.id, entry_id)
    # exclude_unset: only fields the client sent, so omitted fields keep
    # their values while an explicit null clears.
    changes = body.model_dump(exclude_unset=True)

    # Keep status and finish date consistent with what is already stored.
    resulting_status = changes.get("status", entry.status)
    if resulting_status == READING:
        if changes.get("finished_on") is not None:
            # Setting a finish date on a book that stays "reading".
            # Same shape as FastAPI's own validation errors, so clients
            # handle both identically.
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=[
                    {"type": "value_error", "loc": ["body", "finished_on"], "msg": READING_WITH_DATE}
                ],
            )
        # Switching a finished book back to "reading" drops its old date.
        changes["finished_on"] = None

    for field, value in changes.items():
        setattr(entry, field, value)
    db.commit()
    db.refresh(entry)
    return entry


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(entry_id: int, current_user: CurrentUser, db: DbSession) -> None:
    entry = _get_own_entry(db, current_user.id, entry_id)
    db.delete(entry)
    db.commit()
