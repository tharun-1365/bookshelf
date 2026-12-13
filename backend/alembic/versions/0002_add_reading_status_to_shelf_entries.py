"""add reading status to shelf_entries

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-13 18:40:15.248600

Adds shelf_entries.status ("reading" or "finished").

Existing rows: the column is NOT NULL with a server default of 'finished',
so PostgreSQL fills every existing row with 'finished' as part of the
ALTER TABLE. Nothing already stored changes meaning.

The two CHECK constraints were written by hand: Alembic's autogenerate
detects new columns but does not compare CHECK constraints.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0002'
down_revision: Union[str, Sequence[str], None] = '0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'shelf_entries',
        sa.Column('status', sa.String(length=20), server_default=sa.text("'finished'"), nullable=False),
    )
    op.create_check_constraint(
        op.f('ck_shelf_entries_status_valid'),
        'shelf_entries',
        "status IN ('reading', 'finished')",
    )
    op.create_check_constraint(
        op.f('ck_shelf_entries_reading_has_no_finish_date'),
        'shelf_entries',
        "status = 'finished' OR finished_on IS NULL",
    )


def downgrade() -> None:
    """Downgrade schema.

    Books marked "reading" lose that marker and look like finished books
    without a date; the rows themselves are kept.
    """
    op.drop_constraint(op.f('ck_shelf_entries_reading_has_no_finish_date'), 'shelf_entries', type_='check')
    op.drop_constraint(op.f('ck_shelf_entries_status_valid'), 'shelf_entries', type_='check')
    op.drop_column('shelf_entries', 'status')
