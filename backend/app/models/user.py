"""User account."""

from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, Identity, Integer, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        # Usernames appear in public URLs (/u/<username>), so the allowed
        # characters are enforced by the database, not only by the API.
        CheckConstraint("username ~ '^[a-z0-9_]{3,30}$'", name="username_format"),
        # Emails are stored lowercased so the unique constraint is
        # effectively case-insensitive.
        CheckConstraint("email = lower(email)", name="email_lowercase"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    username: Mapped[str] = mapped_column(String(30), unique=True)
    # Output of a password hashing function (step 4); never the password itself.
    password_hash: Mapped[str] = mapped_column(String(255))
    # False hides the public shelf page for this user.
    shelf_public: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    shelf_entries: Mapped[list["ShelfEntry"]] = relationship(  # noqa: F821
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,  # let the database's ON DELETE CASCADE do the work
    )
