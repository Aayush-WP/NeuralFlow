"""Add worker registration and lifecycle state."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261209_0002"
down_revision: str | None = "20261209_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the workers table."""

    op.create_table(
        "workers",
        sa.Column("worker_id", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column(
            "last_heartbeat",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("status IN ('active', 'draining', 'offline')", name="ck_workers_status"),
        sa.PrimaryKeyConstraint("worker_id"),
    )
    op.create_index("ix_workers_status", "workers", ["status"])


def downgrade() -> None:
    """Drop worker persistence."""

    op.drop_index("ix_workers_status", table_name="workers")
    op.drop_table("workers")
