"""Add daily reception queue entries for checked-in bookings."""

from alembic import op
import sqlalchemy as sa

revision = "004_reception_queue"
down_revision = "003_registration_number"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "service_jobs",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("center_id", sa.String(64), sa.ForeignKey("centers.id"), nullable=False),
        sa.Column("appointment_id", sa.String(64), sa.ForeignKey("appointments.id"), nullable=False, unique=True),
        sa.Column("service_date", sa.Date(), nullable=False),
        sa.Column("queue_category", sa.String(20), nullable=False),
        sa.Column("queue_number", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("checked_in_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("center_id", "service_date", "queue_category", "queue_number"),
    )
    op.create_index("ix_service_jobs_center_id", "service_jobs", ["center_id"])


def downgrade() -> None:
    op.drop_table("service_jobs")