"""add timestamped transcript segments and transcript language

Revision ID: e4a7c1b9d2f6
Revises: c3f8a2d5e914
Create Date: 2026-12-16

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e4a7c1b9d2f6"
down_revision: Union[str, None] = "c3f8a2d5e914"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("lessons", sa.Column("transcript_language", sa.String(16), nullable=True))
    op.add_column("lessons", sa.Column("transcript_is_generated", sa.Boolean(), nullable=True))
    op.create_table(
        "transcript_segments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("lesson_id", sa.Integer(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("start_ms", sa.Integer(), nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["lesson_id"], ["lessons.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_transcript_segments_lesson_position",
        "transcript_segments",
        ["lesson_id", "position"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("uq_transcript_segments_lesson_position", table_name="transcript_segments")
    op.drop_table("transcript_segments")
    op.drop_column("lessons", "transcript_is_generated")
    op.drop_column("lessons", "transcript_language")
