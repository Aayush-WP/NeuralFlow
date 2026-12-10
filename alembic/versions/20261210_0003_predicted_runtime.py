"""Persist model runtime estimates for the latest job attempt."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261210_0003"
down_revision: str | None = "20261209_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add a nullable runtime estimate to jobs."""

    op.add_column("jobs", sa.Column("predicted_ms", sa.Float(), nullable=True))


def downgrade() -> None:
    """Remove the runtime estimate field."""

    op.drop_column("jobs", "predicted_ms")
