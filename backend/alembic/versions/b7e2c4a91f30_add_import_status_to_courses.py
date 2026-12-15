"""add import_status to courses

Revision ID: b7e2c4a91f30
Revises: d6bef82b2171
Create Date: 2026-12-15

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b7e2c4a91f30"
down_revision: Union[str, None] = "d6bef82b2171"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Existing courses were imported synchronously, so they are all "ready".
    op.add_column(
        "courses",
        sa.Column("import_status", sa.String(), nullable=False, server_default="ready"),
    )


def downgrade() -> None:
    op.drop_column("courses", "import_status")
