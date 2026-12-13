"""Shelf queries shared by the private (/api/books) and public
(/api/users/{username}/shelf) endpoints, so both always agree on order
and counts.
"""

from dataclasses import dataclass

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import ShelfEntry

READING = "reading"
FINISHED = "finished"


@dataclass
class ShelfSlice:
    items: list[ShelfEntry]
    total: int  # every entry on the shelf, not just this page
    finished_count: int
    reading_count: int


def load_shelf(db: Session, user_id: int, limit: int, offset: int) -> ShelfSlice:
    owned = ShelfEntry.user_id == user_id

    # One grouped query gives both counts: SELECT status, count(*) ... GROUP BY status
    counts = dict(
        db.execute(
            select(ShelfEntry.status, func.count()).where(owned).group_by(ShelfEntry.status)
        ).all()
    )
    finished = counts.get(FINISHED, 0)
    reading = counts.get(READING, 0)

    items = db.scalars(
        select(ShelfEntry)
        .where(owned)
        .order_by(
            # 1. Books being read first.
            case((ShelfEntry.status == READING, 0), else_=1),
            # 2. Then most recently finished; finished books without a date last.
            ShelfEntry.finished_on.desc().nulls_last(),
            # 3. id breaks ties so the order (and therefore paging) is stable.
            ShelfEntry.id.desc(),
        )
        .limit(limit)
        .offset(offset)
    ).all()

    return ShelfSlice(
        items=list(items),
        total=finished + reading,
        finished_count=finished,
        reading_count=reading,
    )
