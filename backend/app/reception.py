from datetime import UTC, date, datetime, time, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import require_center, require_roles
from app.models import Appointment, ServiceJob, User
from app.scheduling import as_utc, locked_center
from app.schemas import BoardAppointment, DailyBoard, JobUpdate, QueueEntry, StaffMember

router = APIRouter(prefix="/api/v1/centers", tags=["reception"])


def queue_view(job: ServiceJob) -> QueueEntry:
    return QueueEntry(
        id=job.id, reference=job.appointment.reference,
        customer_name=job.appointment.customer_name,
        registration_number=job.appointment.registration_number,
        service_name=job.appointment.service.name,
        queue_category=job.queue_category, queue_number=job.queue_number,
        status=job.status, checked_in_at=as_utc(job.checked_in_at),
        assigned_worker_id=job.assigned_worker_id,
        assigned_worker_name=job.assigned_worker_name,
        started_at=as_utc(job.started_at) if job.started_at else None,
        estimated_completion_at=as_utc(job.estimated_completion_at) if job.estimated_completion_at else None,
        completed_at=as_utc(job.completed_at) if job.completed_at else None,
        notes=job.notes,
        delay_note=job.delay_note,
    )


@router.get("/{center_id}/daily-board", response_model=DailyBoard)
def daily_board(
    center_id: str,
    user: Annotated[User, Depends(require_roles("worker", "admin"))],
    date: date | None = None,
    db: Session = Depends(get_db),
):
    require_center(user, center_id)
    from app.centers import find_center

    center = find_center(center_id, db)
    zone = ZoneInfo(center.time_zone)
    day = date or datetime.now(zone).date()
    start = datetime.combine(day, time.min, zone).astimezone(UTC)
    end = datetime.combine(day + timedelta(days=1), time.min, zone).astimezone(UTC)
    appointments = list(db.scalars(select(Appointment).where(
        Appointment.center_id == center_id,
        Appointment.status.in_(["booked", "checked_in"]),
        Appointment.starts_at >= start,
        Appointment.starts_at < end,
    ).order_by(Appointment.starts_at, Appointment.registration_number)))
    jobs = list(db.scalars(select(ServiceJob).where(
        ServiceJob.center_id == center_id, ServiceJob.service_date == day,
    ).order_by(ServiceJob.queue_category, ServiceJob.queue_number)))
    return DailyBoard(
        date=day, center_time_zone=center.time_zone, daily_intake_limit=center.daily_intake_limit,
        booked_count=len(appointments),
        checked_in_count=sum(item.status == "checked_in" for item in appointments),
        appointments=[BoardAppointment(
            reference=item.reference, starts_at=as_utc(item.starts_at),
            customer_name=item.customer_name, registration_number=item.registration_number,
            service_name=item.service.name, status=item.status,
        ) for item in appointments],
        queues=[queue_view(job) for job in jobs],
    )


@router.post("/{center_id}/appointments/{reference}/check-in", response_model=QueueEntry)
def check_in(
    center_id: str,
    reference: str,
    user: Annotated[User, Depends(require_roles("worker"))],
    db: Session = Depends(get_db),
):
    require_center(user, center_id)
    center = locked_center(center_id, db)
    appointment = db.scalar(select(Appointment).where(
        Appointment.center_id == center_id, Appointment.reference == reference,
    ))
    if appointment is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    if appointment.status == "checked_in":
        job = db.scalar(select(ServiceJob).where(ServiceJob.appointment_id == appointment.id))
        if job is not None:
            return queue_view(job)
    if appointment.status != "booked":
        raise HTTPException(status_code=409, detail="This booking cannot be checked in")
    zone = ZoneInfo(center.time_zone)
    now = datetime.now(UTC)
    today = now.astimezone(zone).date()
    if as_utc(appointment.starts_at).astimezone(zone).date() != today:
        raise HTTPException(status_code=409, detail="Check-in is available on the appointment date")

    category = appointment.service.queue_category
    last_number = db.scalar(select(func.max(ServiceJob.queue_number)).where(
        ServiceJob.center_id == center_id, ServiceJob.service_date == today,
        ServiceJob.queue_category == category,
    )) or 0
    job = ServiceJob(
        center_id=center_id, appointment_id=appointment.id, service_date=today,
        queue_category=category, queue_number=last_number + 1,
        status="waiting", checked_in_at=now,
        assigned_worker_id=user.id, assigned_worker_name=user.name,
        estimated_completion_at=appointment.planned_ends_at,
    )
    appointment.status = "checked_in"
    db.add(job)
    db.commit()
    db.refresh(job)
    return queue_view(job)


@router.get("/{center_id}/workers", response_model=list[StaffMember])
def list_workers(
    center_id: str,
    user: Annotated[User, Depends(require_roles("worker", "admin"))],
    db: Session = Depends(get_db),
):
    require_center(user, center_id)
    from app.centers import find_center

    find_center(center_id, db)
    staff = db.scalars(select(User).where(
        User.center_id == center_id, User.role.in_(["worker", "admin"]),
    ).order_by(User.name))
    return [StaffMember(id=item.id, name=item.name, email=item.email, role=item.role) for item in staff]


@router.patch("/{center_id}/jobs/{job_id}", response_model=QueueEntry)
def update_job(
    center_id: str,
    job_id: str,
    data: JobUpdate,
    user: Annotated[User, Depends(require_roles("worker", "admin"))],
    db: Session = Depends(get_db),
):
    require_center(user, center_id)
    job = db.scalar(select(ServiceJob).where(ServiceJob.id == job_id, ServiceJob.center_id == center_id))
    if job is None:
        raise HTTPException(status_code=404, detail="Service job not found")
    if data.status == "delayed" and not (data.delay_note or "").strip():
        raise HTTPException(status_code=422, detail="A delay needs a short reason")

    if data.assigned_worker_id:
        worker = db.get(User, data.assigned_worker_id)
        if worker is None or worker.role != "worker" or worker.center_id != center_id:
            raise HTTPException(status_code=422, detail="Choose a worker from this center")
        job.assigned_worker_id = worker.id
        job.assigned_worker_name = worker.name
    else:
        job.assigned_worker_id = None
        job.assigned_worker_name = None

    now = datetime.now(UTC)
    job.status = data.status
    job.notes = (data.notes or "").strip() or None
    job.delay_note = (data.delay_note or "").strip() or None
    if data.estimated_completion_at is not None:
        job.estimated_completion_at = data.estimated_completion_at.astimezone(UTC)
    if data.status == "in_service" and job.started_at is None:
        job.started_at = now
    if data.status == "ready":
        if job.started_at is None:
            job.started_at = now
        job.completed_at = now
    elif data.status != "ready":
        job.completed_at = None
    db.commit()
    db.refresh(job)
    return queue_view(job)