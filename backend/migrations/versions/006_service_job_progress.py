"""Record service progress separately from the assigned worker."""

from alembic import op
import sqlalchemy as sa

revision = "006_service_job_progress"
down_revision = "005_auth_and_worker_assignment"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("service_jobs") as batch_op:
        batch_op.add_column(sa.Column("started_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("estimated_completion_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("notes", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("delay_note", sa.String(300), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("service_jobs") as batch_op:
        batch_op.drop_column("delay_note")
        batch_op.drop_column("notes")
        batch_op.drop_column("completed_at")
        batch_op.drop_column("estimated_completion_at")
        batch_op.drop_column("started_at")
