"""Account registration and session endpoints."""

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.config import get_settings
from app.deps import ACCESS_TOKEN_COOKIE, CurrentUser, DbSession
from app.models import User
from app.schemas.auth import LoginRequest, RegisterRequest, UserOut, UserUpdate
from app.security import create_access_token, hash_password, verify_password_or_dummy

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_session_cookie(response: Response, user_id: int) -> None:
    settings = get_settings()
    response.set_cookie(
        key=ACCESS_TOKEN_COOKIE,
        value=create_access_token(user_id),
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
        # httponly: JavaScript cannot read the cookie, so an XSS bug cannot
        # steal the token.
        httponly=True,
        # lax: the browser does not attach the cookie to cross-site POSTs,
        # which blocks the classic CSRF attack.
        samesite="lax",
        secure=settings.cookie_secure,
    )


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, response: Response, db: DbSession) -> User:
    # Friendly pre-checks so the client learns which field collides.
    if db.scalar(select(User.id).where(User.email == body.email)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="email already registered")
    if db.scalar(select(User.id).where(User.username == body.username)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="username already taken")

    user = User(
        email=body.email,
        username=body.username,
        password_hash=hash_password(body.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        # Two simultaneous requests can both pass the pre-checks; the unique
        # constraints in the database are the real guard.
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, detail="email or username already in use")
    db.refresh(user)

    _set_session_cookie(response, user.id)  # registering also logs in
    return user


@router.post("/login", response_model=UserOut)
def login(body: LoginRequest, response: Response, db: DbSession) -> User:
    user = db.scalar(select(User).where(User.email == body.email))
    password_ok = verify_password_or_dummy(
        body.password, user.password_hash if user is not None else None
    )
    if user is None or not password_ok:
        # One message for both cases: do not reveal which emails exist.
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="invalid email or password")

    _set_session_cookie(response, user.id)
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> None:
    # Attributes must match the ones used when setting the cookie, or the
    # browser treats this as a different cookie and keeps the old one.
    response.delete_cookie(
        key=ACCESS_TOKEN_COOKIE,
        path="/",
        httponly=True,
        samesite="lax",
        secure=get_settings().cookie_secure,
    )


@router.get("/me", response_model=UserOut)
def me(current_user: CurrentUser) -> User:
    return current_user


@router.patch("/me", response_model=UserOut)
def update_me(body: UserUpdate, current_user: CurrentUser, db: DbSession) -> User:
    current_user.shelf_public = body.shelf_public
    db.commit()
    db.refresh(current_user)
    return current_user
