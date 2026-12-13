"""One finished book on one user's shelf."""

from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class ShelfEntry(Base):
    __tablename__ = "shelf_entries"
    __table_args__ = (
        # NULL rating = not rated; otherwise 1 to 5.
        CheckConstraint("rating BETWEEN 1 AND 5", name="rating_range"),
        # The shelf query is always "this user's entries, newest finished
        # first", so one composite index serves it.
        Index("ix_shelf_entries_user_id_finished_on", "user_id", "finished_on"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(300))
    author: Mapped[str] = mapped_column(String(200))
    rating: Mapped[int | None] = mapped_column(SmallInteger)
    # Private to the owner; never returned by the public shelf endpoint.
    notes: Mapped[str | None] = mapped_column(Text)
    finished_on: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="shelf_entries")  # noqa: F821
