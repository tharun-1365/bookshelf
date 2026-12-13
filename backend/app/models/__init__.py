"""ORM models.

Importing every model here registers its table on Base.metadata, which is
what Alembic compares against the live database when generating migrations.
"""

from app.models.shelf_entry import ShelfEntry
from app.models.user import User

__all__ = ["ShelfEntry", "User"]
