"""Rename motorcycle details to registration number, preserving existing values."""

from alembic import op
import sqlalchemy as sa

revision = "003_registration_number"
down_revision = "002_appointments"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("appointments", "bike_details", new_column_name="registration_number",
                    existing_type=sa.String(200), existing_nullable=False)


def downgrade() -> None:
    op.alter_column("appointments", "registration_number", new_column_name="bike_details",
                    existing_type=sa.String(200), existing_nullable=False)