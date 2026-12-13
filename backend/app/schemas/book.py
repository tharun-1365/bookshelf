"""Request and response shapes for shelf entries (books being read or finished)."""

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

# Lengths mirror the column sizes in app/models/shelf_entry.py.
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
Author = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Rating = Annotated[int, Field(ge=1, le=5)]
Notes = Annotated[str, StringConstraints(strip_whitespace=True, max_length=10_000)]
# "reading" is shown as "Ongoing" in the UI.
Status = Literal["reading", "finished"]

READING_WITH_DATE = "a book you are still reading cannot have a finish date"


def _empty_to_none(value: str | None) -> str | None:
    return value or None


class BookCreate(BaseModel):
    title: Title
    author: Author
    status: Status = "finished"
    rating: Rating | None = None
    notes: Notes | None = None
    finished_on: date | None = None

    _blank_notes = field_validator("notes")(_empty_to_none)

    @model_validator(mode="after")
    def _no_finish_date_while_reading(self) -> "BookCreate":
        if self.status == "reading" and self.finished_on is not None:
            raise ValueError(READING_WITH_DATE)
        return self


class BookUpdate(BaseModel):
    """PATCH body: only the fields present in the request are changed.

    Sending a field as null clears it (rating, notes, finished_on).
    title, author and status are required columns, so null is rejected.
    """

    title: Title | None = None
    author: Author | None = None
    status: Status | None = None
    rating: Rating | None = None
    notes: Notes | None = None
    finished_on: date | None = None

    _blank_notes = field_validator("notes")(_empty_to_none)

    @field_validator("title", "author", "status")
    @classmethod
    def not_null(cls, value: str | None) -> str:
        # Runs only when the client actually sent the field.
        if value is None:
            raise ValueError("cannot be null")
        return value

    @model_validator(mode="after")
    def _no_finish_date_while_reading(self) -> "BookUpdate":
        # Only the case where one request sets both. A request that changes
        # just one of them is checked against the stored entry in the router.
        if self.status == "reading" and self.finished_on is not None:
            raise ValueError(READING_WITH_DATE)
        return self


class BookOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    author: str
    status: Status
    rating: int | None
    notes: str | None
    finished_on: date | None
    created_at: datetime
    updated_at: datetime


class BookPage(BaseModel):
    items: list[BookOut]
    total: int  # all entries on the shelf, not just this page
    finished_count: int
    reading_count: int
    limit: int
    offset: int
