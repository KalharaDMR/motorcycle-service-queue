from datetime import UTC, datetime, time, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import get_db
from app.main import app
from app.models import Appointment, Base, Bay, Center, OpeningHours, ServiceType


@pytest.fixture
def booking_client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine)
    with sessions() as db:
        center = Center(id="pilot", name="Pilot", time_zone="Asia/Colombo", daily_intake_limit=10)
        center.hours.extend(OpeningHours(weekday=day, opens_at=time(8), closes_at=time(10)) for day in range(7))
        center.bays.extend([Bay(id="bay-1", number=1), Bay(id="bay-2", number=2)])
        center.services.extend([
            ServiceType(id="full", name="Full Service", queue_category="routine", planned_minutes=55),
            ServiceType(id="repair", name="Repair", queue_category="repair", planned_minutes=None),
        ])
        db.add(center)
        db.commit()

    def override_db():
        with sessions() as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as client:
        yield client, sessions
    app.dependency_overrides.clear()
    engine.dispose()


def future_date():
    return (datetime.now(UTC) + timedelta(days=2)).date().isoformat()


def slots(client):
    response = client.get("/api/v1/centers/pilot/availability", params={
        "date": future_date(), "service_type_id": "full",
    })
    assert response.status_code == 200, response.text
    return response.json()


def book(client, start):
    return client.post("/api/v1/appointments", json={
        "center_id": "pilot", "service_type_id": "full", "starts_at": start,
        "customer_name": "Sample Customer", "contact_phone": "0700000000", "registration_number": "ABC-1234",
    })


def test_booking_capacity_lookup_and_cancellation(booking_client):
    client, sessions = booking_client
    start = slots(client)[0]["starts_at"]
    first = book(client, start)
    second = book(client, start)
    assert first.status_code == second.status_code == 201
    assert book(client, start).status_code == 409
    reference = first.json()["reference"]
    assert client.get(f"/api/v1/appointments/{reference}").json()["status"] == "booked"
    cancelled = client.post(f"/api/v1/appointments/{reference}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert book(client, start).status_code == 201
    with sessions() as db:
        active = list(db.scalars(select(Appointment).where(Appointment.status == "booked")))
        assert len({item.planned_bay_id for item in active}) == 2


def test_overlapping_slots_use_separate_bays(booking_client):
    client, _ = booking_client
    available = slots(client)
    assert book(client, available[0]["starts_at"]).status_code == 201
    assert book(client, available[1]["starts_at"]).status_code == 201
    assert book(client, available[2]["starts_at"]).status_code == 409


def test_daily_limit_and_invalid_service(booking_client):
    client, sessions = booking_client
    with sessions() as db:
        db.get(Center, "pilot").daily_intake_limit = 1
        db.commit()
    available = slots(client)
    assert book(client, available[0]["starts_at"]).status_code == 201
    assert slots(client) == []
    assert book(client, available[1]["starts_at"]).status_code == 409
    response = client.get("/api/v1/centers/pilot/availability", params={
        "date": future_date(), "service_type_id": "repair",
    })
    assert response.status_code == 422


def test_booking_rejects_unaligned_and_naive_times(booking_client):
    client, _ = booking_client
    start = datetime.fromisoformat(slots(client)[0]["starts_at"])
    assert book(client, (start + timedelta(minutes=1)).isoformat()).status_code == 409
    assert book(client, start.replace(tzinfo=None).isoformat()).status_code == 422
def test_settings_cannot_invalidate_future_booking(booking_client):
    client, _ = booking_client
    assert book(client, slots(client)[0]["starts_at"]).status_code == 201
    response = client.put("/api/v1/centers/pilot/settings", json={
        "name": "Pilot", "time_zone": "Asia/Colombo", "daily_intake_limit": 10, "bay_count": 2,
        "hours": [{"weekday": day, "opens_at": "09:00", "closes_at": "10:00"} for day in range(7)],
    })
    assert response.status_code == 409