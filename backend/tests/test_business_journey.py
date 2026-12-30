from datetime import UTC, datetime, time, timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.job_workflow import apply_job_update, mark_appointment_no_show
from app.models import Appointment, Base, Bay, Center, OpeningHours, ServiceJob, ServiceType, User
from app.scheduling import available_slots
from app.schemas import JobUpdate
from app.service_reporting import daily_metrics
from app.workshop import active_assignment, update_bay

NOW = datetime(2027, 1, 5, 8, tzinfo=UTC)


@pytest.fixture
def workshop_db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        center = Center(id="center", name="Pilot", time_zone="UTC", daily_intake_limit=2)
        center.hours.append(OpeningHours(weekday=NOW.weekday(), opens_at=time(8), closes_at=time(12)))
        center.bays.append(Bay(id="bay", number=1))
        service = ServiceType(id="full", name="Full service", queue_category="routine", planned_minutes=45)
        center.services.append(service)
        worker = User(id="worker", center_id="center", name="Nimal", email="worker@example.com", role="worker")
        db.add_all([center, worker])
        db.commit()
        yield db, center, service, worker
    engine.dispose()


def booking(start):
    return Appointment(center_id="center", service_type_id="full", planned_bay_id="bay",
                       starts_at=start, planned_ends_at=start + timedelta(minutes=45),
                       status="booked", customer_name="Customer", contact_phone="0700000000",
                       registration_number="ABC-123")


def test_booking_to_collection_persists_events_and_releases_bay(workshop_db):
    db, center, service, worker = workshop_db
    start, end, bay_id = available_slots(center, service, NOW.date(), db, NOW)[0]
    appointment = booking(start)
    db.add(appointment)
    db.flush()
    assert start not in [slot[0] for slot in available_slots(center, service, NOW.date(), db, NOW)]
    appointment.status = "checked_in"
    job = ServiceJob(center_id=center.id, appointment=appointment, service_date=NOW.date(),
                     queue_category="routine", queue_number=1, status="waiting", checked_in_at=start)
    db.add(job)
    db.flush()
    apply_job_update(job, JobUpdate(status="in_service", assigned_worker_id=worker.id), worker, start)
    update_bay(job, "in_service", bay_id, True, db, start)
    db.flush()
    assert active_assignment(job).bay_id == bay_id
    apply_job_update(job, JobUpdate(status="delayed", delay_note="Waiting for parts"), None, start + timedelta(minutes=10))
    apply_job_update(job, JobUpdate(status="in_service"), None, start + timedelta(minutes=15))
    apply_job_update(job, JobUpdate(status="ready"), None, end + timedelta(minutes=5))
    update_bay(job, "ready", None, False, db, end + timedelta(minutes=5))
    apply_job_update(job, JobUpdate(status="collected"), None, end + timedelta(minutes=10))
    job_id = job.id
    db.commit()
    db.expire_all()
    saved = db.get(ServiceJob, job_id)
    assert saved.status == "collected"
    assert active_assignment(saved) is None
    assert saved.assigned_worker_name == "Nimal"
    assert len(saved.events) >= 6
    metrics = daily_metrics([saved])
    assert metrics.collected_count == 1
    assert metrics.average_service_minutes == 50
    assert metrics.worker_totals[0].collected_jobs == 1


def test_no_show_releases_capacity_and_daily_limit(workshop_db):
    db, center, service, _ = workshop_db
    center.daily_intake_limit = 1
    start = NOW + timedelta(minutes=15)
    appointment = booking(start)
    db.add(appointment)
    db.commit()
    assert available_slots(center, service, NOW.date(), db, NOW) == []
    mark_appointment_no_show(appointment, start + timedelta(minutes=15))
    db.commit()
    assert available_slots(center, service, NOW.date(), db, NOW)[0][0] == start
