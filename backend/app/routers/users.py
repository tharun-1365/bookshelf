"""Public, read-only view of a user's shelf. No authentication."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select

from app.deps import DbSession
from app.models import ShelfEntry, User
from app.schemas.public import PublicShelf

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

    owned = ShelfEntry.user_id == user.id
    total = db.scalar(select(func.count()).select_from(ShelfEntry).where(owned))
    items = db.scalars(
        select(ShelfEntry)
        .where(owned)
        .order_by(ShelfEntry.finished_on.desc().nulls_last(), ShelfEntry.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return PublicShelf(
        username=user.username, items=items, total=total, limit=limit, offset=offset
    )
