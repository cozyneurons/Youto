"""add AI quizzes to lessons and a guest quiz quota to users

Revision ID: f2b9d4e6a813
Revises: e4a7c1b9d2f6
Create Date: 2026-12-17

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f2b9d4e6a813"
down_revision: Union[str, None] = "e4a7c1b9d2f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("lessons", sa.Column("quiz", sa.Text(), nullable=True))
    op.add_column("lessons", sa.Column("quiz_generated_at", sa.DateTime(), nullable=True))
    op.add_column(
        "users",
        sa.Column("guest_quizzes_used", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    op.drop_column("users", "guest_quizzes_used")
    op.drop_column("lessons", "quiz_generated_at")
    op.drop_column("lessons", "quiz")
