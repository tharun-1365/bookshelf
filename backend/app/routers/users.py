"""Public, read-only view of a user's shelf. No authentication."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.deps import DbSession
from app.models import User
from app.schemas.public import PublicShelf
from app.shelf import load_shelf

router = APIRouter(prefix="/users", tags=["public"])


@router.get("/{username}/shelf", response_model=PublicShelf)
def public_shelf(
    username: str,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> PublicShelf:
    user = db.scalar(select(User).where(User.username == username.strip().lower()))
    # A hidden shelf answers exactly like a user that does not exist, so
    # switching a shelf to private does not confirm the account is there.
    if user is None or not user.shelf_public:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="shelf not found")

    shelf = load_shelf(db, user.id, limit, offset)
    return PublicShelf(
        username=user.username,
        items=shelf.items,
        total=shelf.total,
        finished_count=shelf.finished_count,
        reading_count=shelf.reading_count,
        limit=limit,
        offset=offset,
    )
