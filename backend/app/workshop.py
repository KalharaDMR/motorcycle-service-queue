from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Bay, BayAssignment, JobEvent, ServiceJob


@dataclass
class JobDetails:
    reference: str | None
    service_name: str
    customer_name: str
    registration_number: str


def job_details(job: ServiceJob) -> JobDetails:
    if job.appointment:
        return JobDetails(job.appointment.reference, job.appointment.service.name,
                          job.appointment.customer_name, job.appointment.registration_number)
    return JobDetails(None, job.walkin_service.name, job.customer_name, job.registration_number)


def active_assignment(job: ServiceJob) -> BayAssignment | None:
    return next((item for item in job.bay_assignments if item.released_at is None), None)


class WorkshopError(ValueError):
    pass


def update_bay(job: ServiceJob, next_status: str, requested_bay: str | None, supplied: bool,
               db: Session, now: datetime | None = None) -> None:
    now = now or datetime.now(UTC)
    current = active_assignment(job)
    if next_status in {"ready", "collected"}:
        if current:
            current.released_at = now
            job.events.append(JobEvent(event_type="bay_changed", previous_value=f"Bay {current.bay.number}",
                                       new_value=None, occurred_at=now))
        return
    if next_status == "waiting":
        if supplied and requested_bay:
            raise WorkshopError("Assign a bay when service starts")
        return

    target_id = requested_bay if supplied else (current.bay_id if current else None)
    if not target_id:
        raise WorkshopError("Choose a work bay before starting service")
    if current and current.bay_id == target_id:
        return
    bay = db.get(Bay, target_id)
    if bay is None or bay.center_id != job.center_id or not bay.is_active:
        raise WorkshopError("Choose an active bay at this center")
    occupant = db.scalar(select(BayAssignment).where(
        BayAssignment.bay_id == target_id, BayAssignment.released_at.is_(None),
    ))
    if occupant and occupant.job_id != job.id:
        raise WorkshopError("This bay is already occupied")
    previous = f"Bay {current.bay.number}" if current else None
    if current:
        current.released_at = now
        db.flush()
    if next_status == "in_service" and job.estimated_completion_at is None and job.queue_category == "routine":
        service = job.appointment.service if job.appointment else job.walkin_service
        if service and service.planned_minutes:
            estimate = now + timedelta(minutes=service.planned_minutes)
            job.estimated_completion_at = estimate
            job.events.append(JobEvent(event_type="estimate_changed", previous_value=None,
                                       new_value=estimate.isoformat(), occurred_at=now))
    job.bay_assignments.append(BayAssignment(bay_id=target_id, assigned_at=now))
    job.events.append(JobEvent(event_type="bay_changed", previous_value=previous,
                               new_value=f"Bay {bay.number}", occurred_at=now))