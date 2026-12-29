from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Appointment, BayAssignment, Center, ServiceJob, ServiceType

SLOT_MINUTES = 15


def as_utc(value: datetime) -> datetime:
    # SQLite returns naive timestamps for timezone-aware columns.
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def service_for_booking(center: Center, service_id: str, db: Session) -> ServiceType:
    service = db.get(ServiceType, service_id)
    if (service is None or service.center_id != center.id or not service.is_active
            or not service.planned_minutes):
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
    if len(bookings) + walkin_count(center.id, day, db) >= center.daily_intake_limit:
        return []

    start = datetime.combine(day, hours.opens_at, zone).astimezone(UTC)
    closing = datetime.combine(day, hours.closes_at, zone).astimezone(UTC)
    reservations = planned_reservations(center, day, start, closing, bookings, db, now)
    if reservations is None:
        return []
    duration = timedelta(minutes=service.planned_minutes)
    bays = [bay.id for bay in center.bays if bay.is_active]
    slots = []
    while start + duration <= closing:
        end = start + duration
        if start > now:
            for bay_id in bays:
                if not any(
                    reserved_bay == bay_id and reserved_start < end and reserved_end > start
                    for reserved_bay, reserved_start, reserved_end in reservations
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

def walkin_count(center_id: str, day: date, db: Session) -> int:
    return db.scalar(select(func.count(ServiceJob.id)).where(
        ServiceJob.center_id == center_id, ServiceJob.service_date == day,
        ServiceJob.appointment_id.is_(None),
    )) or 0


def planned_reservations(center: Center, day: date, start: datetime, closing: datetime,
                         bookings: list[Appointment], db: Session, now: datetime):
    reservations = [(item.planned_bay_id, as_utc(item.starts_at), as_utc(item.planned_ends_at)) for item in bookings]
    zone = ZoneInfo(center.time_zone)
    if day != now.astimezone(zone).date():
        return reservations
    active = db.scalars(select(BayAssignment).join(ServiceJob).where(
        ServiceJob.center_id == center.id, BayAssignment.released_at.is_(None),
    ))
    for assignment in active:
        estimate = assignment.job.estimated_completion_at
        end = as_utc(estimate) if estimate and as_utc(estimate) > now else closing
        reservations.append((assignment.bay_id, now, max(now, end)))

    waiting = db.scalars(select(ServiceJob).where(
        ServiceJob.center_id == center.id, ServiceJob.service_date == day,
        ServiceJob.appointment_id.is_(None), ServiceJob.status == "waiting",
    ).order_by(ServiceJob.checked_in_at, ServiceJob.queue_number))
    bays = [bay.id for bay in center.bays if bay.is_active]
    for job in waiting:
        minutes = job.walkin_service.planned_minutes if job.queue_category == "routine" else None
        earliest = max(now, start)
        best = None
        for bay in bays:
            candidate = earliest
            duration = timedelta(minutes=minutes) if minutes else closing - earliest
            for _, busy_start, busy_end in sorted((r for r in reservations if r[0] == bay), key=lambda r: r[1]):
                if candidate + duration <= busy_start:
                    break
                if candidate < busy_end:
                    candidate = busy_end
            if candidate + duration <= closing and (best is None or candidate < best[1]):
                best = (bay, candidate, candidate + duration)
        if best is None:
            return None
        reservations.append(best)
    return reservations
