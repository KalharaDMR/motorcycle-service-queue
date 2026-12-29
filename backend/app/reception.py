from datetime import UTC, date, datetime, time, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.service_reporting import daily_metrics
from app.job_workflow import WorkflowError, apply_job_update, mark_appointment_no_show
from app.auth import require_center, require_roles
from app.models import Appointment, BayAssignment, Center, ServiceJob, ServiceType, User
from app.scheduling import as_utc, locked_center, walkin_count
from app.workshop import active_assignment, job_details, update_bay, WorkshopError
from app.schemas import BayState, BoardAppointment, DailyBoard, JobUpdate, QueueEntry, StaffMember, WalkInCreate

router = APIRouter(prefix="/api/v1/centers", tags=["reception"])


def queue_view(job: ServiceJob) -> QueueEntry:
    details = job_details(job)
    assignment = active_assignment(job)
    return QueueEntry(
        id=job.id, reference=details.reference,
        customer_name=details.customer_name, registration_number=details.registration_number,
        service_name=details.service_name, bay_id=assignment.bay_id if assignment else None,
        queue_category=job.queue_category, queue_number=job.queue_number,
        status=job.status, checked_in_at=as_utc(job.checked_in_at),
        assigned_worker_id=job.assigned_worker_id,
        assigned_worker_name=job.assigned_worker_name,
        started_at=as_utc(job.started_at) if job.started_at else None,
        estimated_completion_at=as_utc(job.estimated_completion_at) if job.estimated_completion_at else None,
        completed_at=as_utc(job.completed_at) if job.completed_at else None,
        collected_at=as_utc(job.collected_at) if job.collected_at else None,
        inspection_findings=job.inspection_findings, repair_quote_lkr=job.repair_quote_lkr,
        repair_decision=job.repair_decision,
        repair_decision_at=as_utc(job.repair_decision_at) if job.repair_decision_at else None,
        notes=job.notes, delay_note=job.delay_note,
        events=[{
            "event_type": event.event_type, "previous_value": event.previous_value,
            "new_value": event.new_value, "note": event.note, "occurred_at": as_utc(event.occurred_at),
        } for event in job.events],
    )


def bay_states(center: Center, db: Session) -> list[BayState]:
    assignments = db.scalars(select(BayAssignment).join(ServiceJob).where(
        ServiceJob.center_id == center.id, BayAssignment.released_at.is_(None),
    ))
    occupied = {item.bay_id: item.job for item in assignments}
    result = []
    for bay in center.bays:
        if not bay.is_active:
            continue
        job = occupied.get(bay.id)
        result.append(BayState(
            id=bay.id, number=bay.number, job_id=job.id if job else None,
            registration_number=job_details(job).registration_number if job else None,
            worker_name=job.assigned_worker_name if job else None, status=job.status if job else None,
        ))
    return result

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
        Appointment.status.in_(["booked", "checked_in", "no_show"]),
        Appointment.starts_at >= start,
        Appointment.starts_at < end,
    ).order_by(Appointment.starts_at, Appointment.registration_number)))
    jobs = list(db.scalars(select(ServiceJob).where(
        ServiceJob.center_id == center_id, ServiceJob.service_date == day,
    ).order_by(ServiceJob.queue_category, ServiceJob.queue_number)))
    return DailyBoard(
        date=day, center_time_zone=center.time_zone, daily_intake_limit=center.daily_intake_limit,
        booked_count=sum(item.status in {"booked", "checked_in"} for item in appointments),
        no_show_count=sum(item.status == "no_show" for item in appointments),
        metrics=daily_metrics(jobs),
        checked_in_count=sum(item.status == "checked_in" for item in appointments),
        appointments=[BoardAppointment(
            reference=item.reference, starts_at=as_utc(item.starts_at),
            customer_name=item.customer_name, registration_number=item.registration_number,
            service_name=item.service.name, status=item.status,
        ) for item in appointments],
        queues=[queue_view(job) for job in jobs],
        bays=bay_states(center, db), walk_in_count=walkin_count(center_id, day, db),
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
        estimated_completion_at=appointment.planned_ends_at if category == "routine" else None,
    )
    appointment.status = "checked_in"
    db.add(job)
    db.commit()
    db.refresh(job)
    return queue_view(job)


@router.post("/{center_id}/appointments/{reference}/no-show")
def mark_no_show(
    center_id: str,
    reference: str,
    user: Annotated[User, Depends(require_roles("worker"))],
    db: Session = Depends(get_db),
):
    require_center(user, center_id)
    locked_center(center_id, db)
    appointment = db.scalar(select(Appointment).where(
        Appointment.center_id == center_id, Appointment.reference == reference,
    ))
    if appointment is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    try:
        mark_appointment_no_show(appointment, datetime.now(UTC))
    except WorkflowError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    db.commit()
    return {"status": "no_show"}


@router.post("/{center_id}/walk-ins", response_model=QueueEntry, status_code=201)
def register_walkin(
    center_id: str,
    data: WalkInCreate,
    user: Annotated[User, Depends(require_roles("worker"))],
    db: Session = Depends(get_db),
):
    require_center(user, center_id)
    center = locked_center(center_id, db)
    service = db.get(ServiceType, data.service_type_id)
    if service is None or service.center_id != center_id or not service.is_active:
        raise HTTPException(status_code=422, detail="Choose an active service at this center")
    now = datetime.now(UTC)
    zone = ZoneInfo(center.time_zone)
    today = now.astimezone(zone).date()
    start = datetime.combine(today, time.min, zone).astimezone(UTC)
    end = datetime.combine(today + timedelta(days=1), time.min, zone).astimezone(UTC)
    bookings = list(db.scalars(select(Appointment).where(
        Appointment.center_id == center_id, Appointment.status.in_(["booked", "checked_in", "no_show"]),
        Appointment.starts_at >= start, Appointment.starts_at < end,
    )))
    if len(bookings) + walkin_count(center_id, today, db) >= center.daily_intake_limit:
        raise HTTPException(status_code=409, detail="Daily intake limit reached")
    if any(item.registration_number.upper() == data.registration_number for item in bookings):
        raise HTTPException(status_code=409, detail="This bike already has a booking today. Use check-in.")
    existing = db.scalar(select(ServiceJob.id).where(
        ServiceJob.center_id == center_id, ServiceJob.service_date == today,
        ServiceJob.appointment_id.is_(None), ServiceJob.registration_number == data.registration_number,
    ))
    if existing:
        raise HTTPException(status_code=409, detail="This bike is already registered today")
    last_number = db.scalar(select(func.max(ServiceJob.queue_number)).where(
        ServiceJob.center_id == center_id, ServiceJob.service_date == today,
        ServiceJob.queue_category == service.queue_category,
    )) or 0
    job = ServiceJob(
        center_id=center_id, appointment_id=None, service_type_id=service.id,
        customer_name=data.customer_name, contact_phone=data.contact_phone,
        registration_number=data.registration_number, service_date=today,
        queue_category=service.queue_category, queue_number=last_number + 1,
        status="waiting", checked_in_at=now,
    )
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
    locked_center(center_id, db)
    job = db.scalar(select(ServiceJob).where(ServiceJob.id == job_id, ServiceJob.center_id == center_id).with_for_update())
    if job is None:
        raise HTTPException(status_code=404, detail="Service job not found")
    worker = None
    if data.assigned_worker_id:
        worker = db.get(User, data.assigned_worker_id)
        if worker is None or worker.role != "worker" or worker.center_id != center_id:
            raise HTTPException(status_code=422, detail="Choose a worker from this center")
    try:
        apply_job_update(job, data, worker)
        update_bay(job, data.status, data.bay_id, "bay_id" in data.model_fields_set, db)
    except (WorkflowError, WorkshopError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    db.commit()
    db.refresh(job)
    return queue_view(job)