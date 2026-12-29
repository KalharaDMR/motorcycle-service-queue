"""Add authentication accounts, booking ownership and worker assignment."""

from alembic import op
import sqlalchemy as sa

revision = "005_auth_and_worker_assignment"
down_revision = "004_reception_queue"
branch_labels = None
depends_on = None

naming_convention = {
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
}


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("center_id", sa.String(64), sa.ForeignKey("centers.id"), nullable=True),
        sa.Column("email", sa.String(320), nullable=False, unique=True),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=True),
        sa.Column("google_sub", sa.String(255), nullable=True, unique=True),
        sa.CheckConstraint("role IN ('customer', 'worker', 'admin')"),
    )
    op.create_index("ix_users_center_id", "users", ["center_id"])
    with op.batch_alter_table("appointments", naming_convention=naming_convention) as batch_op:
        batch_op.add_column(
            sa.Column(
                "customer_id",
                sa.String(64),
                sa.ForeignKey("users.id", name="fk_appointments_customer_id_users"),
                nullable=True,
            ),
        )
        batch_op.create_index("ix_appointments_customer_id", ["customer_id"])
    with op.batch_alter_table("service_jobs", naming_convention=naming_convention) as batch_op:
        batch_op.add_column(
            sa.Column(
                "assigned_worker_id",
                sa.String(64),
                sa.ForeignKey("users.id", name="fk_service_jobs_assigned_worker_id_users"),
                nullable=True,
            ),
        )
        batch_op.add_column(sa.Column("assigned_worker_name", sa.String(150), nullable=True))
        batch_op.create_index("ix_service_jobs_assigned_worker_id", ["assigned_worker_id"])


def downgrade() -> None:
    with op.batch_alter_table("service_jobs", naming_convention=naming_convention) as batch_op:
        batch_op.drop_index("ix_service_jobs_assigned_worker_id")
        batch_op.drop_column("assigned_worker_name")
        batch_op.drop_column("assigned_worker_id")
    with op.batch_alter_table("appointments", naming_convention=naming_convention) as batch_op:
        batch_op.drop_index("ix_appointments_customer_id")
        batch_op.drop_column("customer_id")
    op.drop_index("ix_users_center_id", table_name="users")
    op.drop_table("users")
