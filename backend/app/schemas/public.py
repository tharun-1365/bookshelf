"""Response shapes for the public, logged-out view of a shelf.

These list exactly what a stranger may see. Anything not named here
(email, notes, timestamps of edits) cannot appear in a public response.
"""

from datetime import date

from pydantic import BaseModel, ConfigDict

from app.schemas.book import Status


class PublicBook(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    author: str
    status: Status
    rating: int | None
    finished_on: date | None


class PublicShelf(BaseModel):
    username: str
    items: list[PublicBook]
    total: int
    finished_count: int
    reading_count: int
    limit: int
    offset: int
