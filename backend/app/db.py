"""Database engine, declarative base, and per-request session handling.

Engine  = one per process; owns the connection pool to PostgreSQL.
Base    = parent class of every ORM model; its metadata is the full schema.
Session = one per HTTP request; a unit of work (transaction scope) that
          borrows a pooled connection and returns it when the request ends.
"""

from collections.abc import Iterator

from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

# Deterministic constraint names (pk_users, uq_users_email, ...). Without this
# PostgreSQL invents names, and later migrations that drop or alter a
# constraint have nothing stable to refer to.
NAMING_CONVENTION = {
    "pk": "pk_%(table_name)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


engine = create_engine(
    get_settings().database_url,
    # Test each pooled connection before use, so a connection dropped by the
    # database (restart, idle timeout) is replaced instead of raising.
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """FastAPI dependency: open a session for one request, always close it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
