from datetime import UTC, datetime

from app.models import JobEvent, ServiceJob, User
from app.schemas import JobUpdate
from app.scheduling import as_utc

TRANSITIONS = {
    "waiting": {"in_service"},
    "in_service": {"delayed", "ready"},
    "delayed": {"in_service"},
    "ready": set(),
}


class WorkflowError(ValueError):
    pass


def apply_job_update(job: ServiceJob, data: JobUpdate, worker: User | None, now: datetime | None = None) -> None:
    now = now or datetime.now(UTC)
    fields = data.model_fields_set
    worker_id = job.assigned_worker_id
    worker_name = job.assigned_worker_name
    if "assigned_worker_id" in fields:
        worker_id = worker.id if worker else None
        worker_name = worker.name if worker else None

    if data.status != job.status and data.status not in TRANSITIONS.get(job.status, set()):
        raise WorkflowError(f"Cannot move a job from {job.status} to {data.status}")
    if data.status in {"in_service", "delayed", "ready"} and not worker_id:
        raise WorkflowError("Assign a worker before starting service")
    if job.status == "ready" and worker_id != job.assigned_worker_id:
        raise WorkflowError("A ready job's worker cannot be changed")
    delay = (data.delay_note if "delay_note" in fields else job.delay_note) or ""
    if data.status == "delayed" and not delay.strip():
        raise WorkflowError("A delay needs a short reason")

    estimate = job.estimated_completion_at
    if "estimated_completion_at" in fields:
        estimate = data.estimated_completion_at.astimezone(UTC) if data.estimated_completion_at else None
        if estimate and job.started_at and estimate < as_utc(job.started_at):
            raise WorkflowError("Estimated completion cannot be before the service started")
    if job.status == "ready" and "estimated_completion_at" in fields:
        old = as_utc(job.estimated_completion_at) if job.estimated_completion_at else None
        if estimate != old:
            raise WorkflowError("A ready job's estimate cannot be changed")

    def event(kind: str, previous: str | None, current: str | None, note: str | None = None):
        job.events.append(JobEvent(
            event_type=kind, previous_value=previous, new_value=current,
            note=note, occurred_at=now,
        ))

    if worker_id != job.assigned_worker_id:
        event("worker_changed", job.assigned_worker_name, worker_name)
        job.assigned_worker_id = worker_id
        job.assigned_worker_name = worker_name
    if data.status != job.status:
        event("status_changed", job.status, data.status, delay.strip() if data.status == "delayed" else None)
        job.status = data.status
        if data.status == "in_service" and job.started_at is None:
            job.started_at = now
        if data.status == "ready":
            job.completed_at = now
    if "estimated_completion_at" in fields:
        old = as_utc(job.estimated_completion_at) if job.estimated_completion_at else None
        if estimate != old:
            event("estimate_changed", old.isoformat() if old else None, estimate.isoformat() if estimate else None)
            job.estimated_completion_at = estimate
    if "notes" in fields:
        job.notes = (data.notes or "").strip() or None
    job.delay_note = (delay.strip() or None) if data.status == "delayed" else None