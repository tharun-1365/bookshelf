"""Request and response shapes for the auth endpoints.

Schemas are separate from ORM models on purpose: the model has
password_hash, the response schema does not, so the hash cannot leak into
a response by accident.
"""

from datetime import datetime
from typing import Annotated

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
)


def _strip_and_lower(value: object) -> object:
    return value.strip().lower() if isinstance(value, str) else value


# Normalise first ("  Reader_1 " -> "reader_1"), then enforce the same pattern
# as the database CHECK constraint.
Username = Annotated[
    str,
    BeforeValidator(_strip_and_lower),
    StringConstraints(pattern=r"^[a-z0-9_]{3,30}$"),
]
# Upper bound: hashing is deliberately expensive, so unbounded input would
# let one request burn arbitrary CPU.
Password = Annotated[str, Field(min_length=8, max_length=128)]


class RegisterRequest(BaseModel):
    email: EmailStr
    username: Username
    password: Password

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        return value.lower()


class LoginRequest(BaseModel):
    email: EmailStr
    password: Annotated[str, Field(min_length=1, max_length=128)]

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        return value.lower()


class UserUpdate(BaseModel):
    """PATCH body for the logged-in user's own settings."""

    shelf_public: bool


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    username: str
    shelf_public: bool
    created_at: datetime
