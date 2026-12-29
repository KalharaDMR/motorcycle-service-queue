from collections import Counter
from typing import Annotated
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import require_center, require_roles
from app.models import Appointment, Bay, BayAssignment, Center, OpeningHours, ServiceJob, ServiceType, User
from app.scheduling import as_utc, locked_center
from app.schemas import CenterRead, CenterUpdate, ServiceInput, ServiceRead

router = APIRouter(prefix="/api/v1/centers", tags=["centers"])


def find_center(center_id: str, db: Session) -> Center:
    center = db.get(Center, center_id)
    if center is None:
        raise HTTPException(status_code=404, detail="Center not found")
    return center


@router.get("", response_model=list[CenterRead])
def list_centers(db: Session = Depends(get_db)):
    return list(db.scalars(select(Center).order_by(Center.name)))


@router.get("/{center_id}/settings", response_model=CenterRead)
def get_settings(center_id: str, db: Session = Depends(get_db)):
    return find_center(center_id, db)



def validate_existing_bookings(center: Center, data: CenterUpdate, db: Session) -> None:
    occupied = db.scalar(select(BayAssignment.id).join(Bay).where(
        Bay.center_id == center.id, Bay.number > data.bay_count, BayAssignment.released_at.is_(None),
    ))
    if occupied:
        raise HTTPException(status_code=409, detail="An occupied bay cannot be deactivated")
    bookings = list(db.scalars(select(Appointment).where(
        Appointment.center_id == center.id,
        Appointment.status.in_(["booked", "checked_in"]),
        Appointment.starts_at >= datetime.now(UTC),
    )))
    if not bookings:
        return
    if data.time_zone != center.time_zone:
        raise HTTPException(status_code=409, detail="Cannot change time zone while future bookings exist")

    zone = ZoneInfo(center.time_zone)
    hours = {day.weekday: day for day in data.hours}
    bay_numbers = {bay.id: bay.number for bay in center.bays}
    daily_counts: Counter = Counter()
    for booking in bookings:
        start = as_utc(booking.starts_at).astimezone(zone)
        end = as_utc(booking.planned_ends_at).astimezone(zone)
        day = hours.get(start.weekday())
        daily_counts[start.date()] += 1
        if (bay_numbers.get(booking.planned_bay_id, data.bay_count + 1) > data.bay_count
                or day is None or start.date() != end.date()
                or start.time() < day.opens_at or end.time() > day.closes_at):
            raise HTTPException(status_code=409, detail="Settings conflict with a future booking")
    if any(count > data.daily_intake_limit for count in daily_counts.values()):
        raise HTTPException(status_code=409, detail="Daily limit is below existing bookings")
@router.put("/{center_id}/settings", response_model=CenterRead)
def update_settings(
    center_id: str,
    data: CenterUpdate,
    user: Annotated[User, Depends(require_roles("admin"))],
    db: Session = Depends(get_db),
):
    require_center(user, center_id)
    center = locked_center(center_id, db)
    validate_existing_bookings(center, data, db)
    center.name = data.name
    center.time_zone = data.time_zone
    center.daily_intake_limit = data.daily_intake_limit
    center.hours.clear()
    db.flush()
    center.hours.extend(OpeningHours(**day.model_dump()) for day in data.hours)

    existing = {bay.number: bay for bay in center.bays}
    for number, bay in existing.items():
        bay.is_active = number <= data.bay_count
    for number in range(1, data.bay_count + 1):
        if number not in existing:
            center.bays.append(Bay(number=number, is_active=True))

    db.commit()
    db.refresh(center)
    return center


@router.post("/{center_id}/services", response_model=ServiceRead, status_code=status.HTTP_201_CREATED)
def create_service(
    center_id: str,
    data: ServiceInput,
    user: Annotated[User, Depends(require_roles("admin"))],
    db: Session = Depends(get_db),
):
    require_center(user, center_id)
    locked_center(center_id, db)
    service = ServiceType(center_id=center_id, **data.model_dump())
    db.add(service)
    db.commit()
    db.refresh(service)
    return service


@router.put("/{center_id}/services/{service_id}", response_model=ServiceRead)
def update_service(
    center_id: str,
    service_id: str,
    data: ServiceInput,
    user: Annotated[User, Depends(require_roles("admin"))],
    db: Session = Depends(get_db),
):
    require_center(user, center_id)
    locked_center(center_id, db)
    service = db.get(ServiceType, service_id)
    if service is None or service.center_id != center_id:
        raise HTTPException(status_code=404, detail="Service not found")
    for key, value in data.model_dump().items():
        setattr(service, key, value)
    db.commit()
    db.refresh(service)
    return service