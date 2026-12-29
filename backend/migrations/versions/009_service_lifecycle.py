"""Close service jobs and record repair assessments and missed appointments."""

from alembic import op
import sqlalchemy as sa

revision = "009_service_lifecycle"
down_revision = "008_walkins_bays"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("appointments") as batch:
        batch.add_column(sa.Column("no_show_at", sa.DateTime(timezone=True), nullable=True))
    with op.batch_alter_table("service_jobs") as batch:
        batch.add_column(sa.Column("collected_at", sa.DateTime(timezone=True), nullable=True))
        batch.add_column(sa.Column("inspection_findings", sa.Text(), nullable=True))
        batch.add_column(sa.Column("repair_quote_lkr", sa.Numeric(12, 2), nullable=True))
        batch.add_column(sa.Column("repair_decision", sa.String(20), nullable=True))
        batch.add_column(sa.Column("repair_decision_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("service_jobs") as batch:
        for column in ("repair_decision_at", "repair_decision", "repair_quote_lkr", "inspection_findings", "collected_at"):
            batch.drop_column(column)
    with op.batch_alter_table("appointments") as batch:
        batch.drop_column("no_show_at")