"""seed owner role

Revision ID: 50be8a73dbaf
Revises: bd6d0e940548
Create Date: 2026-12-24 22:30:00.000000

"""

from typing import Sequence, Union
from uuid import uuid7

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import insert

# revision identifiers, used by Alembic.
revision: str = "50be8a73dbaf"
down_revision: Union[str, Sequence[str], None] = "bd6d0e940548"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# A frozen copy of the role name, so later changes to the code don't alter history.
_OWNER_ROLE = "Owner"

_roles = sa.table(
    "roles",
    sa.column("id", sa.Uuid()),
    sa.column("name", sa.String(255)),
    schema="platform",
)


def upgrade() -> None:
    """Upgrade schema."""
    # The role may already exist, created through the API before this migration.
    op.execute(
        insert(_roles)
        .values(id=uuid7(), name=_OWNER_ROLE)
        .on_conflict_do_nothing(index_elements=[sa.text("lower(name)")])
    )


def downgrade() -> None:
    """Downgrade schema."""
    # Keep the role: it may predate this migration, and memberships refer to it.
