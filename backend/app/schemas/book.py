"""Request and response shapes for shelf entries (books a user has finished)."""

from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

# Lengths mirror the column sizes in app/models/shelf_entry.py.
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
Author = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Rating = Annotated[int, Field(ge=1, le=5)]
Notes = Annotated[str, StringConstraints(strip_whitespace=True, max_length=10_000)]


def _empty_to_none(value: str | None) -> str | None:
    return value or None


class BookCreate(BaseModel):
    title: Title
    author: Author
    rating: Rating | None = None
    notes: Notes | None = None
    finished_on: date | None = None

    _blank_notes = field_validator("notes")(_empty_to_none)


class BookUpdate(BaseModel):
    """PATCH body: only the fields present in the request are changed.

    Sending a field as null clears it (rating, notes, finished_on).
    title and author are required columns, so null is rejected for them.
    """

    title: Title | None = None
    author: Author | None = None
    rating: Rating | None = None
    notes: Notes | None = None
    finished_on: date | None = None

    _blank_notes = field_validator("notes")(_empty_to_none)

    @field_validator("title", "author")
    @classmethod
    def not_null(cls, value: str | None) -> str:
        # Runs only when the client actually sent the field.
        if value is None:
            raise ValueError("cannot be null")
        return value


class BookOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    author: str
    rating: int | None
    notes: str | None
    finished_on: date | None
    created_at: datetime
    updated_at: datetime


class BookPage(BaseModel):
    items: list[BookOut]
    total: int  # all entries on the shelf, not just this page
    limit: int
    offset: int
