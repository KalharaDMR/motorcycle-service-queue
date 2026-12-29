from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.job_workflow import WorkflowError, apply_job_update
from app.models import ServiceJob, User
from app.schemas import JobUpdate
from app.service_reporting import daily_metrics

NOW = datetime(2027, 1, 5, 9, tzinfo=UTC)


def job(category="repair"):
    return ServiceJob(
        id="job", queue_category=category, status="waiting", checked_in_at=NOW,
        assigned_worker_id=None, assigned_worker_name=None,
    )


def test_repair_approval_start_ready_and_collection():
    item = job()
    worker = User(id="worker", name="Nimal")
    with pytest.raises(WorkflowError, match="approval"):
        apply_job_update(item, JobUpdate(status="in_service", assigned_worker_id="worker"), worker, NOW)
    with pytest.raises(WorkflowError, match="findings"):
        apply_job_update(item, JobUpdate(status="waiting", repair_decision="approved"), None, NOW)
    apply_job_update(item, JobUpdate(status="waiting", inspection_findings="Brake pads worn",
                                     repair_quote_lkr="4500.00", repair_decision="approved"), None, NOW)
    assert item.repair_quote_lkr == Decimal("4500.00")
    assert item.repair_decision_at == NOW
    apply_job_update(item, JobUpdate(status="in_service", assigned_worker_id="worker"), worker, NOW + timedelta(minutes=5))
    apply_job_update(item, JobUpdate(status="ready"), None, NOW + timedelta(minutes=35))
    apply_job_update(item, JobUpdate(status="collected"), None, NOW + timedelta(minutes=45))
    assert item.completed_at == NOW + timedelta(minutes=35)
    assert item.collected_at == NOW + timedelta(minutes=45)
    with pytest.raises(WorkflowError):
        apply_job_update(item, JobUpdate(status="in_service"), None, NOW)


def test_declined_repair_can_be_collected_without_starting_work():
    item = job()
    apply_job_update(item, JobUpdate(status="waiting", inspection_findings="Engine inspection",
                                     repair_decision="declined"), None, NOW)
    apply_job_update(item, JobUpdate(status="ready"), None, NOW)
    apply_job_update(item, JobUpdate(status="collected"), None, NOW)
    assert item.started_at is None
    assert item.collected_at == NOW


def test_changing_quote_resets_approval():
    item = job()
    apply_job_update(item, JobUpdate(status="waiting", inspection_findings="Chain worn",
                                     repair_quote_lkr="1000", repair_decision="approved"), None, NOW)
    apply_job_update(item, JobUpdate(status="waiting", repair_quote_lkr="1500"), None, NOW)
    assert item.repair_decision == "pending"
    assert item.repair_decision_at is None


def test_daily_metrics_excludes_unstarted_jobs_from_averages():
    first = job("routine")
    first.started_at = NOW + timedelta(minutes=10)
    first.completed_at = NOW + timedelta(minutes=55)
    first.status = "collected"
    first.assigned_worker_id, first.assigned_worker_name = "w", "Nimal"
    second = job()
    metrics = daily_metrics([first, second])
    assert metrics.average_wait_minutes == 10
    assert metrics.average_service_minutes == 45
    assert metrics.collected_count == 1
    assert metrics.worker_totals[0].collected_jobs == 1
    assert daily_metrics([]).average_wait_minutes is None

def test_no_show_requires_grace_period_and_preserves_first_timestamp():
    from app.job_workflow import mark_appointment_no_show
    from app.models import Appointment

    appointment = Appointment(status="booked", starts_at=NOW)
    with pytest.raises(WorkflowError, match="15 minutes"):
        mark_appointment_no_show(appointment, NOW + timedelta(minutes=14))
    mark_appointment_no_show(appointment, NOW + timedelta(minutes=15))
    mark_appointment_no_show(appointment, NOW + timedelta(minutes=30))
    assert appointment.no_show_at == NOW + timedelta(minutes=15)
    appointment.status = "checked_in"
    with pytest.raises(WorkflowError):
        mark_appointment_no_show(appointment, NOW + timedelta(minutes=30))
