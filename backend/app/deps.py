"""Shared FastAPI dependencies."""

from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User
from app.security import decode_access_token

ACCESS_TOKEN_COOKIE = "access_token"


def get_current_user(
    db: Annotated[Session, Depends(get_db)],
    access_token: Annotated[str | None, Cookie(alias=ACCESS_TOKEN_COOKIE)] = None,
) -> User:
    """Resolve the logged-in user from the session cookie, or respond 401.

    Any endpoint that declares this dependency is protected: the handler body
    only runs for an authenticated user.
    """
    unauthenticated = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED, detail="not authenticated"
    )
    if access_token is None:
        raise unauthenticated
    user_id = decode_access_token(access_token)
    if user_id is None:
        raise unauthenticated
    user = db.get(User, user_id)
    if user is None:  # valid token, but the account was deleted since
        raise unauthenticated
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
DbSession = Annotated[Session, Depends(get_db)]
