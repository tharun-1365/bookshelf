"""Password hashing and session tokens.

Passwords: stored only as argon2id hashes. argon2id is deliberately slow and
memory-hard, so a stolen users table cannot be brute-forced cheaply. Each hash
embeds its own random salt and parameters, so no separate salt column exists.

Sessions: a signed JWT (JSON Web Token) carrying the user id and an expiry.
The server keeps no session table; it trusts a token because only it knows
the signing key. Trade-off: a token cannot be revoked before it expires.
"""

from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.config import get_settings

_hasher = PasswordHasher()  # argon2id with the library's recommended parameters

# Hash of a throwaway value, used to spend the same time on a login attempt
# for an email that does not exist (see verify_password_or_dummy).
_DUMMY_HASH = _hasher.hash("dummy-password-for-timing")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def verify_password_or_dummy(password: str, password_hash: str | None) -> bool:
    """Verify against the real hash, or burn equal time when there is none.

    Without this, "unknown email" would answer faster than "wrong password",
    and response time alone would reveal which emails are registered.
    """
    if password_hash is None:
        verify_password(password, _DUMMY_HASH)
        return False
    return verify_password(password, password_hash)


def create_access_token(user_id: int) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),  # subject: who the token is about
        "iat": now,  # issued at
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> int | None:
    """Return the user id if the token is authentic and unexpired, else None."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            # Fixed allow-list: never accept the algorithm named by the token.
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "exp"]},
        )
        return int(payload["sub"])
    except (jwt.PyJWTError, ValueError):
        return None
