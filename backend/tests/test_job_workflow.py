from datetime import UTC, datetime, timedelta

import pytest

from app.job_workflow import WorkflowError, apply_job_update
from app.models import ServiceJob, User
from app.schemas import JobUpdate

NOW = datetime(2027, 1, 5, 9, tzinfo=UTC)


def make_job():
    return ServiceJob(
        status="waiting", assigned_worker_id=None, assigned_worker_name=None,
        started_at=None, completed_at=None, estimated_completion_at=NOW + timedelta(hours=1),
        notes=None, delay_note=None,
    )


def worker():
    return User(id="worker-1", name="Kasun")


def test_assign_start_delay_resume_and_finish():
    job = make_job()
    apply_job_update(job, JobUpdate(status="waiting", assigned_worker_id="worker-1"), worker(), NOW)
    apply_job_update(job, JobUpdate(status="in_service"), None, NOW)
    apply_job_update(job, JobUpdate(status="delayed", delay_note="Waiting for a part"), None, NOW + timedelta(minutes=10))
    apply_job_update(job, JobUpdate(status="in_service"), None, NOW + timedelta(minutes=20))
    apply_job_update(job, JobUpdate(status="ready"), None, NOW + timedelta(minutes=50))
    assert job.assigned_worker_name == "Kasun"
    assert job.started_at == NOW
    assert job.completed_at == NOW + timedelta(minutes=50)
    assert [event.event_type for event in job.events] == [
        "worker_changed", "status_changed", "status_changed", "status_changed", "status_changed",
    ]
    assert job.events[2].note == "Waiting for a part"


def test_rejects_skipped_steps_and_unassigned_start():
    job = make_job()
    with pytest.raises(WorkflowError):
        apply_job_update(job, JobUpdate(status="ready"), None, NOW)
    with pytest.raises(WorkflowError):
        apply_job_update(job, JobUpdate(status="in_service"), None, NOW)
    assert job.status == "waiting"
    assert not job.events


def test_reassignment_and_estimate_history():
    job = make_job()
    apply_job_update(job, JobUpdate(status="in_service", assigned_worker_id="worker-1"), worker(), NOW)
    other = User(id="worker-2", name="Nimal")
    estimate = NOW + timedelta(hours=2)
    apply_job_update(job, JobUpdate(status="in_service", assigned_worker_id="worker-2",
                                   estimated_completion_at=estimate), other, NOW)
    assert job.assigned_worker_name == "Nimal"
    assert job.estimated_completion_at == estimate
    assert [event.event_type for event in job.events][-2:] == ["worker_changed", "estimate_changed"]
    with pytest.raises(WorkflowError):
        apply_job_update(job, JobUpdate(status="delayed"), None, NOW)
def test_queue_response_includes_job_history():
    from app.schemas import QueueEntry

    entry = QueueEntry(
        id="job-1", reference="booking-1", customer_name="Sample", registration_number="ABC-1234",
        service_name="Full Service", queue_category="routine", queue_number=1, status="waiting",
        checked_in_at=NOW,
        events=[{"event_type": "worker_changed", "previous_value": None,
                 "new_value": "Kasun", "note": None, "occurred_at": NOW}],
    )
    assert entry.model_dump()["events"][0]["new_value"] == "Kasun"