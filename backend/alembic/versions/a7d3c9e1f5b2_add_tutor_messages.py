"""add AI tutor chats and a guest tutor-question quota

Revision ID: a7d3c9e1f5b2
Revises: f2b9d4e6a813
Create Date: 2026-12-18

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a7d3c9e1f5b2"
down_revision: Union[str, None] = "f2b9d4e6a813"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "tutor_messages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("lesson_id", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(16), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("at_seconds", sa.Integer(), nullable=True),
        sa.Column("grounded", sa.Boolean(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["lesson_id"], ["lessons.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_tutor_messages_user_lesson_id",
        "tutor_messages",
        ["user_id", "lesson_id", "id"],
    )
    # The FK on lesson_id alone needs its own index so deleting a lesson stays fast.
    op.create_index("ix_tutor_messages_lesson_id", "tutor_messages", ["lesson_id"])
    op.add_column(
        "users",
        sa.Column("guest_questions_used", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    op.drop_column("users", "guest_questions_used")
    op.drop_index("ix_tutor_messages_lesson_id", table_name="tutor_messages")
    op.drop_index("ix_tutor_messages_user_lesson_id", table_name="tutor_messages")
    op.drop_table("tutor_messages")
