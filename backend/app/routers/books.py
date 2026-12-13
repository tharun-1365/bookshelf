"""The logged-in user's own shelf: list, add, read, edit, delete.

Authorization rule for this whole router: every query is scoped to
current_user.id. An entry that belongs to someone else is indistinguishable
from one that does not exist (404), so ids cannot be probed.
"""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select

from app.deps import CurrentUser, DbSession
from app.models import ShelfEntry
from app.schemas.book import BookCreate, BookOut, BookPage, BookUpdate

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
    owned = ShelfEntry.user_id == current_user.id
    total = db.scalar(select(func.count()).select_from(ShelfEntry).where(owned))
    items = db.scalars(
        select(ShelfEntry)
        .where(owned)
        # Most recently finished first; entries without a date go last.
        # id breaks ties so the order (and therefore paging) is stable.
        .order_by(ShelfEntry.finished_on.desc().nulls_last(), ShelfEntry.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return BookPage(items=items, total=total, limit=limit, offset=offset)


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
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(entry, field, value)
    db.commit()
    db.refresh(entry)
    return entry


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(entry_id: int, current_user: CurrentUser, db: DbSession) -> None:
    entry = _get_own_entry(db, current_user.id, entry_id)
    db.delete(entry)
    db.commit()
