from datetime import UTC, datetime, timedelta

from app.models import Appointment, JobEvent, ServiceJob, User
from app.schemas import JobUpdate
from app.scheduling import as_utc

TRANSITIONS = {
    "waiting": {"in_service"},
    "in_service": {"delayed", "ready"},
    "delayed": {"in_service"},
    "ready": {"collected"},
    "collected": set(),
}


class WorkflowError(ValueError):
    pass


def apply_job_update(job: ServiceJob, data: JobUpdate, worker: User | None, now: datetime | None = None) -> None:
    now = now or datetime.now(UTC)
    fields = data.model_fields_set
    worker_id, worker_name = job.assigned_worker_id, job.assigned_worker_name
    if "assigned_worker_id" in fields:
        worker_id, worker_name = (worker.id, worker.name) if worker else (None, None)

    findings = job.inspection_findings
    quote = job.repair_quote_lkr
    decision = job.repair_decision
    repair_fields = {"inspection_findings", "repair_quote_lkr", "repair_decision"}
    if fields & repair_fields:
        if job.queue_category != "repair":
            raise WorkflowError("Repair assessments are only available for repair jobs")
        if job.status != "waiting":
            raise WorkflowError("The repair assessment cannot change after work has started")
        if "inspection_findings" in fields:
            findings = (data.inspection_findings or "").strip() or None
        if "repair_quote_lkr" in fields:
            quote = data.repair_quote_lkr
        if findings != job.inspection_findings or quote != job.repair_quote_lkr:
            decision = "pending"
        if "repair_decision" in fields:
            decision = data.repair_decision or "pending"
        if decision == "approved" and (not findings or quote is None):
            raise WorkflowError("Record inspection findings and a quote before approval")
        if decision == "declined" and not findings:
            raise WorkflowError("Record inspection findings before declining a repair")

    declined = job.queue_category == "repair" and decision == "declined"
    allowed = set(TRANSITIONS.get(job.status, set()))
    if job.status == "waiting" and declined:
        allowed = {"ready"}
    if data.status != job.status and data.status not in allowed:
        raise WorkflowError(f"Cannot move a job from {job.status} to {data.status}")
    if job.status == "waiting" and data.status == "in_service" and job.queue_category == "repair" and decision != "approved":
        raise WorkflowError("Record customer approval before starting a repair")
    if data.status in {"in_service", "delayed", "ready", "collected"} and not worker_id:
        if not (declined and data.status in {"ready", "collected"}):
            raise WorkflowError("Assign a worker before starting service")
    if job.status in {"ready", "collected"} and worker_id != job.assigned_worker_id:
        raise WorkflowError("A finished job's worker cannot be changed")
    delay = (data.delay_note if "delay_note" in fields else job.delay_note) or ""
    if data.status == "delayed" and not delay.strip():
        raise WorkflowError("A delay needs a short reason")

    estimate = as_utc(job.estimated_completion_at) if job.estimated_completion_at else None
    if "estimated_completion_at" in fields:
        estimate = data.estimated_completion_at.astimezone(UTC) if data.estimated_completion_at else None
        if estimate and job.started_at and estimate < as_utc(job.started_at):
            raise WorkflowError("Estimated completion cannot be before the service started")
    old_estimate = as_utc(job.estimated_completion_at) if job.estimated_completion_at else None
    if job.status in {"ready", "collected"} and estimate != old_estimate:
        raise WorkflowError("A finished job's estimate cannot be changed")

    def event(kind: str, previous: str | None, current: str | None, note: str | None = None):
        job.events.append(JobEvent(event_type=kind, previous_value=previous, new_value=current,
                                   note=note, occurred_at=now))

    if fields & repair_fields:
        if findings != job.inspection_findings or quote != job.repair_quote_lkr:
            event("assessment_changed", None, None)
        if decision != job.repair_decision:
            event("repair_decision", job.repair_decision, decision)
            job.repair_decision_at = now if decision in {"approved", "declined"} else None
        job.inspection_findings, job.repair_quote_lkr, job.repair_decision = findings, quote, decision
    if worker_id != job.assigned_worker_id:
        event("worker_changed", job.assigned_worker_name, worker_name)
        job.assigned_worker_id, job.assigned_worker_name = worker_id, worker_name
    if data.status != job.status:
        event("status_changed", job.status, data.status, delay.strip() if data.status == "delayed" else None)
        job.status = data.status
        if data.status == "in_service" and job.started_at is None:
            job.started_at = now
        if data.status == "ready":
            job.completed_at = now
        if data.status == "collected":
            job.collected_at = now
    if "estimated_completion_at" in fields and estimate != old_estimate:
        event("estimate_changed", old_estimate.isoformat() if old_estimate else None,
              estimate.isoformat() if estimate else None)
        job.estimated_completion_at = estimate
    if "notes" in fields:
        job.notes = (data.notes or "").strip() or None
    job.delay_note = (delay.strip() or None) if data.status == "delayed" else None

def mark_appointment_no_show(appointment: Appointment, now: datetime) -> None:
    if appointment.status == "no_show":
        return
    if appointment.status != "booked":
        raise WorkflowError("Only an unchecked booking can be marked absent")
    if now < as_utc(appointment.starts_at) + timedelta(minutes=15):
        raise WorkflowError("Wait 15 minutes after the appointment time")
    appointment.status = "no_show"
    appointment.no_show_at = now
