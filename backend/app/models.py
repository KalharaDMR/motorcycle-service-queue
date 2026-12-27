from datetime import datetime, time
from uuid import uuid4

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String, Time, UniqueConstraint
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

    center: Mapped[Center] = relationship()
    service: Mapped[ServiceType] = relationship()
