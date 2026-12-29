from datetime import date, datetime, time
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, Numeric, String, Text, Time, UniqueConstraint, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def new_id() -> str:
    return str(uuid4())


class Base(DeclarativeBase):
    pass


class Center(Base):
    __tablename__ = "centers"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(150))
    time_zone: Mapped[str] = mapped_column(String(80))
    daily_intake_limit: Mapped[int] = mapped_column(Integer)

    hours: Mapped[list["OpeningHours"]] = relationship(cascade="all, delete-orphan", order_by="OpeningHours.weekday")
    bays: Mapped[list["Bay"]] = relationship(order_by="Bay.number")
    services: Mapped[list["ServiceType"]] = relationship(order_by="ServiceType.name")
    users: Mapped[list["User"]] = relationship(back_populates="center")


class OpeningHours(Base):
    __tablename__ = "opening_hours"
    __table_args__ = (CheckConstraint("weekday >= 0 AND weekday <= 6"),)

    center_id: Mapped[str] = mapped_column(ForeignKey("centers.id"), primary_key=True)
    weekday: Mapped[int] = mapped_column(Integer, primary_key=True)
    opens_at: Mapped[time] = mapped_column(Time)
    closes_at: Mapped[time] = mapped_column(Time)


class Bay(Base):
    __tablename__ = "bays"
    __table_args__ = (UniqueConstraint("center_id", "number"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_id)
    center_id: Mapped[str] = mapped_column(ForeignKey("centers.id"))
    number: Mapped[int] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class ServiceType(Base):
    __tablename__ = "service_types"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_id)
    center_id: Mapped[str] = mapped_column(ForeignKey("centers.id"))
    name: Mapped[str] = mapped_column(String(100))
    queue_category: Mapped[str] = mapped_column(String(20))
    planned_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Appointment(Base):
    __tablename__ = "appointments"
    __table_args__ = (UniqueConstraint("reference"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_id)
    reference: Mapped[str] = mapped_column(String(64), default=new_id)
    center_id: Mapped[str] = mapped_column(ForeignKey("centers.id"), index=True)
    service_type_id: Mapped[str] = mapped_column(ForeignKey("service_types.id"))
    planned_bay_id: Mapped[str] = mapped_column(ForeignKey("bays.id"))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    planned_ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), default="booked")
    customer_name: Mapped[str] = mapped_column(String(150))
    contact_phone: Mapped[str] = mapped_column(String(30))
    registration_number: Mapped[str] = mapped_column(String(200))
    no_show_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    customer_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)

    center: Mapped[Center] = relationship()
    service: Mapped[ServiceType] = relationship()
    customer: Mapped["User | None"] = relationship()
    job: Mapped["ServiceJob | None"] = relationship(back_populates="appointment", uselist=False)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("email"),
        UniqueConstraint("google_sub"),
        CheckConstraint("role IN ('customer', 'worker', 'admin')"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_id)
    center_id: Mapped[str | None] = mapped_column(ForeignKey("centers.id"), nullable=True, index=True)
    email: Mapped[str] = mapped_column(String(320))
    name: Mapped[str] = mapped_column(String(150))
    role: Mapped[str] = mapped_column(String(20))
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    google_sub: Mapped[str | None] = mapped_column(String(255), nullable=True)

    center: Mapped[Center | None] = relationship(back_populates="users")

class ServiceJob(Base):
    __tablename__ = "service_jobs"
    __table_args__ = (UniqueConstraint("center_id", "service_date", "queue_category", "queue_number"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_id)
    center_id: Mapped[str] = mapped_column(ForeignKey("centers.id"), index=True)
    appointment_id: Mapped[str | None] = mapped_column(ForeignKey("appointments.id"), unique=True, nullable=True)
    service_type_id: Mapped[str | None] = mapped_column(ForeignKey("service_types.id"), nullable=True)
    customer_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    contact_phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    registration_number: Mapped[str | None] = mapped_column(String(200), nullable=True)
    service_date: Mapped[date] = mapped_column(Date)
    queue_category: Mapped[str] = mapped_column(String(20))
    queue_number: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), default="waiting")
    checked_in_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    assigned_worker_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    assigned_worker_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    estimated_completion_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    collected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    inspection_findings: Mapped[str | None] = mapped_column(Text, nullable=True)
    repair_quote_lkr: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    repair_decision: Mapped[str | None] = mapped_column(String(20), nullable=True)
    repair_decision_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    delay_note: Mapped[str | None] = mapped_column(String(300), nullable=True)

    appointment: Mapped[Appointment | None] = relationship(back_populates="job")
    assigned_worker: Mapped[User | None] = relationship()
    events: Mapped[list["JobEvent"]] = relationship(
        back_populates="job", cascade="all, delete-orphan", order_by="JobEvent.occurred_at",
    )


    walkin_service: Mapped[ServiceType | None] = relationship()
    bay_assignments: Mapped[list["BayAssignment"]] = relationship(
        back_populates="job", order_by="BayAssignment.assigned_at",
    )


class BayAssignment(Base):
    __tablename__ = "bay_assignments"
    __table_args__ = (
        Index("uq_active_job_id", "job_id", unique=True, postgresql_where=text("released_at IS NULL"), sqlite_where=text("released_at IS NULL")),
        Index("uq_active_bay_id", "bay_id", unique=True, postgresql_where=text("released_at IS NULL"), sqlite_where=text("released_at IS NULL")),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_id)
    job_id: Mapped[str] = mapped_column(ForeignKey("service_jobs.id"))
    bay_id: Mapped[str] = mapped_column(ForeignKey("bays.id"))
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    released_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    job: Mapped[ServiceJob] = relationship(back_populates="bay_assignments")
    bay: Mapped[Bay] = relationship()
class JobEvent(Base):

    __tablename__ = "job_events"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_id)
    job_id: Mapped[str] = mapped_column(ForeignKey("service_jobs.id"), index=True)
    event_type: Mapped[str] = mapped_column(String(30))
    previous_value: Mapped[str | None] = mapped_column(String(200), nullable=True)
    new_value: Mapped[str | None] = mapped_column(String(200), nullable=True)
    note: Mapped[str | None] = mapped_column(String(300), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    job: Mapped[ServiceJob] = relationship(back_populates="events")
