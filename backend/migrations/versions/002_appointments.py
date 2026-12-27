"""Add planned full-service appointments."""

from alembic import op
import sqlalchemy as sa

revision = "002_appointments"
down_revision = "001_center_configuration"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "appointments",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("reference", sa.String(64), nullable=False, unique=True),
        sa.Column("center_id", sa.String(64), sa.ForeignKey("centers.id"), nullable=False),
        sa.Column("service_type_id", sa.String(64), sa.ForeignKey("service_types.id"), nullable=False),
        sa.Column("planned_bay_id", sa.String(64), sa.ForeignKey("bays.id"), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("planned_ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("customer_name", sa.String(150), nullable=False),
        sa.Column("contact_phone", sa.String(30), nullable=False),
        sa.Column("bike_details", sa.String(200), nullable=False),
    )
    op.create_index("ix_appointments_center_id", "appointments", ["center_id"])
    op.create_index("ix_appointments_starts_at", "appointments", ["starts_at"])


def downgrade() -> None:
    op.drop_table("appointments")