from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Appointment, Center, ServiceType

SLOT_MINUTES = 15


def as_utc(value: datetime) -> datetime:
    # SQLite returns naive timestamps for timezone-aware columns.
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def service_for_booking(center: Center, service_id: str, db: Session) -> ServiceType:
    service = db.get(ServiceType, service_id)
    if (service is None or service.center_id != center.id or not service.is_active
            or service.queue_category != "routine" or not service.planned_minutes):
        raise HTTPException(status_code=422, detail="Service is not available for booking")
    return service


def available_slots(
    center: Center, service: ServiceType, day: date, db: Session, now: datetime | None = None,
) -> list[tuple[datetime, datetime, str]]:
    now = now or datetime.now(UTC)
    zone = ZoneInfo(center.time_zone)
    hours = next((item for item in center.hours if item.weekday == day.weekday()), None)
    if hours is None or day < now.astimezone(zone).date():
        return []

    day_start = datetime.combine(day, time.min, zone).astimezone(UTC)
    day_end = datetime.combine(day + timedelta(days=1), time.min, zone).astimezone(UTC)
    bookings = list(db.scalars(select(Appointment).where(
        Appointment.center_id == center.id,
        Appointment.status.in_(["booked", "checked_in"]),
        Appointment.starts_at >= day_start,
        Appointment.starts_at < day_end,
    )))
    if len(bookings) >= center.daily_intake_limit:
        return []

    start = datetime.combine(day, hours.opens_at, zone).astimezone(UTC)
    closing = datetime.combine(day, hours.closes_at, zone).astimezone(UTC)
    duration = timedelta(minutes=service.planned_minutes)
    bays = [bay.id for bay in center.bays if bay.is_active]
    slots = []
    while start + duration <= closing:
        end = start + duration
        if start > now:
            for bay_id in bays:
                if not any(
                    booking.planned_bay_id == bay_id
                    and as_utc(booking.starts_at) < end
                    and as_utc(booking.planned_ends_at) > start
                    for booking in bookings
                ):
                    slots.append((start, end, bay_id))
                    break
        start += timedelta(minutes=SLOT_MINUTES)
    return slots


def locked_center(center_id: str, db: Session) -> Center:
    center = db.scalar(select(Center).where(Center.id == center_id).with_for_update())
    if center is None:
        raise HTTPException(status_code=404, detail="Center not found")
    return center