"""Create center configuration and illustrative pilot data."""

from datetime import time

from alembic import op
import sqlalchemy as sa

revision = "001_center_configuration"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "centers",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("time_zone", sa.String(80), nullable=False),
        sa.Column("daily_intake_limit", sa.Integer(), nullable=False),
    )
    op.create_table(
        "opening_hours",
        sa.Column("center_id", sa.String(64), sa.ForeignKey("centers.id"), primary_key=True),
        sa.Column("weekday", sa.Integer(), primary_key=True),
        sa.Column("opens_at", sa.Time(), nullable=False),
        sa.Column("closes_at", sa.Time(), nullable=False),
        sa.CheckConstraint("weekday >= 0 AND weekday <= 6"),
    )
    op.create_table(
        "bays",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("center_id", sa.String(64), sa.ForeignKey("centers.id"), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.UniqueConstraint("center_id", "number"),
    )
    op.create_table(
        "service_types",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("center_id", sa.String(64), sa.ForeignKey("centers.id"), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("queue_category", sa.String(20), nullable=False),
        sa.Column("planned_minutes", sa.Integer(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
    )

    centers = sa.table(
        "centers", sa.column("id", sa.String), sa.column("name", sa.String),
        sa.column("time_zone", sa.String), sa.column("daily_intake_limit", sa.Integer),
    )
    hours = sa.table(
        "opening_hours", sa.column("center_id", sa.String), sa.column("weekday", sa.Integer),
        sa.column("opens_at", sa.Time), sa.column("closes_at", sa.Time),
    )
    bays = sa.table(
        "bays", sa.column("id", sa.String), sa.column("center_id", sa.String),
        sa.column("number", sa.Integer), sa.column("is_active", sa.Boolean),
    )
    services = sa.table(
        "service_types", sa.column("id", sa.String), sa.column("center_id", sa.String),
        sa.column("name", sa.String), sa.column("queue_category", sa.String),
        sa.column("planned_minutes", sa.Integer), sa.column("is_active", sa.Boolean),
    )
    op.bulk_insert(centers, [{
        "id": "horana-pilot", "name": "Horana Pilot Center",
        "time_zone": "Asia/Colombo", "daily_intake_limit": 30,
    }])
    op.bulk_insert(hours, [
        {"center_id": "horana-pilot", "weekday": day, "opens_at": time(8), "closes_at": time(17)}
        for day in range(6)
    ])
    op.bulk_insert(bays, [
        {"id": f"horana-bay-{n}", "center_id": "horana-pilot", "number": n, "is_active": True}
        for n in range(1, 7)
    ])
    op.bulk_insert(services, [
        {"id": "horana-full", "center_id": "horana-pilot", "name": "Full Service",
         "queue_category": "routine", "planned_minutes": 55, "is_active": True},
        {"id": "horana-oil", "center_id": "horana-pilot", "name": "Oil Change",
         "queue_category": "routine", "planned_minutes": 20, "is_active": True},
        {"id": "horana-repair", "center_id": "horana-pilot", "name": "Repair",
         "queue_category": "repair", "planned_minutes": None, "is_active": True},
    ])


def downgrade() -> None:
    op.drop_table("service_types")
    op.drop_table("bays")
    op.drop_table("opening_hours")
    op.drop_table("centers")