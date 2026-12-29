from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.centers import find_center
from app.auth import require_roles
from app.database import get_db
from app.models import Appointment, User
from app.scheduling import as_utc, available_slots, locked_center, service_for_booking
from app.schemas import AppointmentCreate, AppointmentRead, SlotRead

router = APIRouter(prefix="/api/v1", tags=["appointments"])


@router.get("/centers/{center_id}/availability", response_model=list[SlotRead])
def availability(center_id: str, date: date, service_type_id: str, db: Session = Depends(get_db)):
    center = find_center(center_id, db)
    service = service_for_booking(center, service_type_id, db)
    return [
        SlotRead(starts_at=start, estimated_collection_at=end if service.queue_category == "routine" else None)
        for start, end, _ in available_slots(center, service, date, db)
    ]


def appointment_view(appointment: Appointment) -> AppointmentRead:
    job = appointment.job
    collection = job.estimated_completion_at if job and job.estimated_completion_at else (
        appointment.planned_ends_at if appointment.service.queue_category == "routine" else None
    )
    return AppointmentRead(
        reference=appointment.reference,
        center_id=appointment.center_id,
        service_type_id=appointment.service_type_id,
        starts_at=as_utc(appointment.starts_at),
        estimated_collection_at=as_utc(collection) if collection else None,
        status=appointment.status,
        center_time_zone=appointment.center.time_zone,
        service_name=appointment.service.name,
        registration_number=appointment.registration_number,
        assigned_worker_name=job.assigned_worker_name if job else None,
        job_status=job.status if job else None,
        started_at=as_utc(job.started_at) if job and job.started_at else None,
        actual_completion_at=as_utc(job.completed_at) if job and job.completed_at else None,
        collected_at=as_utc(job.collected_at) if job and job.collected_at else None,
        no_show_at=as_utc(appointment.no_show_at) if appointment.no_show_at else None,
    )


@router.post("/appointments", response_model=AppointmentRead, status_code=status.HTTP_201_CREATED)
def book(
    data: AppointmentCreate,
    user: Annotated[User, Depends(require_roles("customer"))],
    db: Session = Depends(get_db),
):
    center = locked_center(data.center_id, db)
    service = service_for_booking(center, data.service_type_id, db)
    start = data.starts_at.astimezone(UTC)
    day = start.astimezone(ZoneInfo(center.time_zone)).date()
    slots = available_slots(center, service, day, db)
    slot = next((slot for slot in slots if slot[0] == start), None)
    if slot is None:
        raise HTTPException(status_code=409, detail="This slot is no longer available. Choose another time.")
    _, end, bay_id = slot
    appointment = Appointment(
        center_id=center.id, service_type_id=service.id, planned_bay_id=bay_id,
        starts_at=start, planned_ends_at=end, status="booked",
        customer_name=data.customer_name, contact_phone=data.contact_phone, registration_number=data.registration_number,
        customer_id=user.id,
    )
    db.add(appointment)
    db.commit()
    db.refresh(appointment)
    return appointment_view(appointment)


@router.get("/me/bookings", response_model=list[AppointmentRead])
def my_bookings(
    user: Annotated[User, Depends(require_roles("customer"))],
    db: Session = Depends(get_db),
):
    bookings = db.scalars(select(Appointment).where(
        Appointment.customer_id == user.id,
    ).order_by(Appointment.starts_at.desc()))
    return [appointment_view(item) for item in bookings]


def find_appointment(reference: str, db: Session) -> Appointment:
    appointment = db.scalar(select(Appointment).where(Appointment.reference == reference))
    if appointment is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    return appointment


@router.get("/appointments/{reference}", response_model=AppointmentRead)
def get_appointment(
    reference: str,
    user: Annotated[User, Depends(require_roles("customer", "admin"))],
    db: Session = Depends(get_db),
):
    appointment = find_appointment(reference, db)
    if user.role == "customer" and appointment.customer_id != user.id:
        raise HTTPException(status_code=403, detail="This booking belongs to another customer")
    return appointment_view(appointment)


@router.post("/appointments/{reference}/cancel", response_model=AppointmentRead)
def cancel_appointment(
    reference: str,
    user: Annotated[User, Depends(require_roles("customer", "admin"))],
    db: Session = Depends(get_db),
):
    appointment = find_appointment(reference, db)
    if user.role == "customer" and appointment.customer_id != user.id:
        raise HTTPException(status_code=403, detail="This booking belongs to another customer")
    locked_center(appointment.center_id, db)
    db.refresh(appointment)
    if appointment.status != "booked" or as_utc(appointment.starts_at) <= datetime.now(UTC):
        raise HTTPException(status_code=409, detail="Only upcoming bookings can be cancelled")
    appointment.status = "cancelled"
    db.commit()
    return appointment_view(appointment)