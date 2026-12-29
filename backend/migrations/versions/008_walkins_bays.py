"""Support walk-ins and actual shared bay occupancy."""

from alembic import op
import sqlalchemy as sa

revision = "008_walkins_bays"
down_revision = "007_job_events"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("service_jobs") as batch:
        batch.alter_column("appointment_id", existing_type=sa.String(64), nullable=True)
        batch.add_column(sa.Column("service_type_id", sa.String(64), nullable=True))
        batch.add_column(sa.Column("customer_name", sa.String(150), nullable=True))
        batch.add_column(sa.Column("contact_phone", sa.String(30), nullable=True))
        batch.add_column(sa.Column("registration_number", sa.String(200), nullable=True))
        batch.create_foreign_key("fk_job_walkin_service", "service_types", ["service_type_id"], ["id"])
    op.create_table(
        "bay_assignments",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("job_id", sa.String(64), sa.ForeignKey("service_jobs.id"), nullable=False),
        sa.Column("bay_id", sa.String(64), sa.ForeignKey("bays.id"), nullable=False),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("released_at", sa.DateTime(timezone=True), nullable=True),
    )
    for column in ("job_id", "bay_id"):
        op.create_index(
            f"uq_active_{column}", "bay_assignments", [column], unique=True,
            postgresql_where=sa.text("released_at IS NULL"),
            sqlite_where=sa.text("released_at IS NULL"),
        )


def downgrade() -> None:
    connection = op.get_bind()
    if connection.execute(sa.text("SELECT COUNT(*) FROM service_jobs WHERE appointment_id IS NULL")).scalar():
        raise RuntimeError("Walk-in jobs must be preserved before downgrading")
    op.drop_table("bay_assignments")
    with op.batch_alter_table("service_jobs") as batch:
        batch.drop_constraint("fk_job_walkin_service", type_="foreignkey")
        batch.drop_column("registration_number")
        batch.drop_column("contact_phone")
        batch.drop_column("customer_name")
        batch.drop_column("service_type_id")
        batch.alter_column("appointment_id", existing_type=sa.String(64), nullable=False)