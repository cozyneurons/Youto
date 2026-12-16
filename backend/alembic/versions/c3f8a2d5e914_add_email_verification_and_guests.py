"""add email verification and guest accounts to users

Revision ID: c3f8a2d5e914
Revises: b7e2c4a91f30
Create Date: 2026-12-16

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c3f8a2d5e914"
down_revision: Union[str, None] = "b7e2c4a91f30"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("email_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "users",
        sa.Column("is_guest", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    for column in ("guest_imports_used", "guest_summaries_used", "guest_recommendations_used"):
        op.add_column(
            "users",
            sa.Column(column, sa.Integer(), nullable=False, server_default="0"),
        )
    # Existing users signed up with Google or before verification existed: keep them
    # able to log in.
    op.execute(sa.text("UPDATE users SET email_verified = true"))
    op.create_index("ix_users_is_guest_created_at", "users", ["is_guest", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_users_is_guest_created_at", table_name="users")
    for column in (
        "guest_recommendations_used",
        "guest_summaries_used",
        "guest_imports_used",
        "is_guest",
        "email_verified",
    ):
        op.drop_column("users", column)
