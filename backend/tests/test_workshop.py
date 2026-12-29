from datetime import UTC, datetime, time, timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models import Base, Bay, Center, OpeningHours, ServiceJob, ServiceType
from app.scheduling import available_slots
from app.workshop import WorkshopError, active_assignment, job_details, update_bay

NOW = datetime(2027, 1, 5, 8, tzinfo=UTC)


@pytest.fixture
def workshop():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        center = Center(id="center", name="Center", time_zone="UTC", daily_intake_limit=10)
        center.hours.extend(OpeningHours(weekday=i, opens_at=time(8), closes_at=time(17)) for i in range(7))
        center.bays.append(Bay(id="bay", number=1))
        service = ServiceType(id="full", name="Full Service", queue_category="routine", planned_minutes=55)
        center.services.append(service)
        db.add(center)
        db.commit()
        yield db, center, service
    engine.dispose()


def walkin(number=1):
    return ServiceJob(
        center_id="center", service_type_id="full", appointment_id=None,
        customer_name="Sample", contact_phone="0700000000", registration_number=f"ABC-{number}",
        service_date=NOW.date(), queue_category="routine", queue_number=number,
        status="waiting", checked_in_at=NOW,
    )


def test_waiting_walkin_reserves_planning_capacity(workshop):
    db, center, service = workshop
    assert available_slots(center, service, NOW.date(), db, NOW)[0][0] == NOW + timedelta(minutes=15)
    db.add(walkin())
    db.commit()
    slots = available_slots(center, service, NOW.date(), db, NOW)
    assert slots[0][0] == NOW + timedelta(hours=1)
    assert job_details(db.query(ServiceJob).one()).registration_number == "ABC-1"


def test_bay_cannot_be_double_assigned_and_is_released(workshop):
    db, _, _ = workshop
    first, second = walkin(1), walkin(2)
    db.add_all([first, second])
    db.flush()
    update_bay(first, "in_service", "bay", True, db, NOW)
    db.flush()
    assert active_assignment(first).bay_id == "bay"
    with pytest.raises(WorkshopError):
        update_bay(second, "in_service", "bay", True, db, NOW)
    update_bay(first, "ready", None, False, db, NOW + timedelta(hours=1))
    db.flush()
    update_bay(second, "in_service", "bay", True, db, NOW + timedelta(hours=1))
    assert active_assignment(second).bay_id == "bay"
    assert active_assignment(first) is None
def test_repair_inspection_can_be_booked_without_promising_repair_completion(workshop):
    from app.scheduling import service_for_booking
    from fastapi import HTTPException

    db, center, _ = workshop
    repair = ServiceType(id="inspection", name="Repair inspection", queue_category="repair", planned_minutes=15)
    unknown = ServiceType(id="unknown", name="Unscheduled repair", queue_category="repair", planned_minutes=None)
    center.services.extend([repair, unknown])
    db.commit()
    assert service_for_booking(center, "inspection", db).id == "inspection"
    assert available_slots(center, repair, NOW.date(), db, NOW)
    with pytest.raises(HTTPException) as exc:
        service_for_booking(center, "unknown", db)
    assert exc.value.status_code == 422
