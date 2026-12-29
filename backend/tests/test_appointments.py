from datetime import UTC, datetime, time, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import get_db
from app.main import app
from app.auth import create_access_token, hash_password
from app.models import Appointment, Base, Bay, Center, OpeningHours, ServiceType, User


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
        customer = User(
            id="customer", email="customer@example.com", name="Customer",
            role="customer", password_hash=hash_password("password123"),
        )
        worker = User(
            id="worker", center_id="pilot", email="worker@example.com", name="Worker",
            role="worker", password_hash=hash_password("password123"),
        )
        admin = User(
            id="admin", center_id="pilot", email="admin@example.com", name="Admin",
            role="admin", password_hash=hash_password("password123"),
        )
        db.add_all([customer, worker, admin])
        db.add(center)
        db.commit()
        customer_token = create_access_token(customer)
        worker_token = create_access_token(worker)
        admin_token = create_access_token(admin)

    def override_db():
        with sessions() as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as client:
        yield client, sessions, {
            "Authorization": f"Bearer {customer_token}",
        }, {
            "Authorization": f"Bearer {worker_token}",
        }, {
            "Authorization": f"Bearer {admin_token}",
        }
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


def book(client, start, headers):
    return client.post("/api/v1/appointments", json={
        "center_id": "pilot", "service_type_id": "full", "starts_at": start,
        "customer_name": "Sample Customer", "contact_phone": "0700000000", "registration_number": "ABC-1234",
    }, headers=headers)


def test_booking_capacity_lookup_and_cancellation(booking_client):
    client, sessions, customer_headers, _, _ = booking_client
    start = slots(client)[0]["starts_at"]
    first = book(client, start, customer_headers)
    second = book(client, start, customer_headers)
    assert first.status_code == second.status_code == 201
    assert book(client, start, customer_headers).status_code == 409
    reference = first.json()["reference"]
    assert client.get(f"/api/v1/appointments/{reference}", headers=customer_headers).json()["status"] == "booked"
    cancelled = client.post(f"/api/v1/appointments/{reference}/cancel", headers=customer_headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert book(client, start, customer_headers).status_code == 201
    with sessions() as db:
        active = list(db.scalars(select(Appointment).where(Appointment.status == "booked")))
        assert len({item.planned_bay_id for item in active}) == 2


def test_overlapping_slots_use_separate_bays(booking_client):
    client, _, customer_headers, _, _ = booking_client
    available = slots(client)
    assert book(client, available[0]["starts_at"], customer_headers).status_code == 201
    assert book(client, available[1]["starts_at"], customer_headers).status_code == 201
    assert book(client, available[2]["starts_at"], customer_headers).status_code == 409


def test_daily_limit_and_invalid_service(booking_client):
    client, sessions, customer_headers, _, _ = booking_client
    with sessions() as db:
        db.get(Center, "pilot").daily_intake_limit = 1
        db.commit()
    available = slots(client)
    assert book(client, available[0]["starts_at"], customer_headers).status_code == 201
    assert slots(client) == []
    assert book(client, available[1]["starts_at"], customer_headers).status_code == 409
    response = client.get("/api/v1/centers/pilot/availability", params={
        "date": future_date(), "service_type_id": "repair",
    })
    assert response.status_code == 422


def test_booking_rejects_unaligned_and_naive_times(booking_client):
    client, _, customer_headers, _, _ = booking_client
    start = datetime.fromisoformat(slots(client)[0]["starts_at"])
    assert book(client, (start + timedelta(minutes=1)).isoformat(), customer_headers).status_code == 409
    assert book(client, start.replace(tzinfo=None).isoformat(), customer_headers).status_code == 422
def test_settings_cannot_invalidate_future_booking(booking_client):
    client, _, customer_headers, _, admin_headers = booking_client
    assert book(client, slots(client)[0]["starts_at"], customer_headers).status_code == 201
    response = client.put("/api/v1/centers/pilot/settings", headers=admin_headers, json={
        "name": "Pilot", "time_zone": "Asia/Colombo", "daily_intake_limit": 10, "bay_count": 2,
        "hours": [{"weekday": day, "opens_at": "09:00", "closes_at": "10:00"} for day in range(7)],
    })
    assert response.status_code == 409
def test_reception_check_in_and_daily_queues(booking_client):
    client, sessions, customer_headers, worker_headers, _ = booking_client
    from zoneinfo import ZoneInfo

    zone = ZoneInfo("Asia/Colombo")
    today = datetime.now(zone).date()
    start = datetime.combine(today, time(9), zone).astimezone(UTC)
    with sessions() as db:
        for ref, service_id, bay in [("red-booking", "full", "bay-1"), ("blue-booking", "repair", "bay-2")]:
            db.add(Appointment(
                reference=ref, center_id="pilot", service_type_id=service_id, planned_bay_id=bay,
                starts_at=start, planned_ends_at=start + timedelta(minutes=55), status="booked",
                customer_name="Sample", contact_phone="0700000000", registration_number=ref.upper(),
                customer_id="customer",
            ))
        db.commit()

    red = client.post("/api/v1/centers/pilot/appointments/red-booking/check-in", headers=worker_headers)
    blue = client.post("/api/v1/centers/pilot/appointments/blue-booking/check-in", headers=worker_headers)
    assert red.status_code == blue.status_code == 200
    assert (red.json()["queue_category"], red.json()["queue_number"]) == ("routine", 1)
    assert (blue.json()["queue_category"], blue.json()["queue_number"]) == ("repair", 1)
    assert red.json()["assigned_worker_name"] == "Worker"
    repeated = client.post("/api/v1/centers/pilot/appointments/red-booking/check-in", headers=worker_headers)
    assert repeated.json()["id"] == red.json()["id"]
    board = client.get(
        "/api/v1/centers/pilot/daily-board",
        params={"date": today.isoformat()}, headers=worker_headers,
    )
    assert board.status_code == 200, board.text
    assert board.json()["checked_in_count"] == 2
    assert len(board.json()["queues"]) == 2
    assert client.post("/api/v1/appointments/red-booking/cancel", headers=customer_headers).status_code == 409


def test_check_in_rejects_other_dates(booking_client):
    client, _, customer_headers, worker_headers, _ = booking_client
    booking = book(client, slots(client)[0]["starts_at"], customer_headers)
    assert booking.status_code == 201
    reference = booking.json()["reference"]
    response = client.post(
        f"/api/v1/centers/pilot/appointments/{reference}/check-in",
        headers=worker_headers,
    )
    assert response.status_code == 409


def test_login_register_and_job_progress(booking_client):
    client, sessions, customer_headers, worker_headers, _ = booking_client
    from zoneinfo import ZoneInfo

    from app.models import User

    admin_login = client.post("/api/v1/auth/login", json={
        "email": "admin@example.com", "password": "password123",
    })
    worker_login = client.post("/api/v1/auth/login", json={
        "email": "worker@example.com", "password": "password123",
    })
    assert admin_login.status_code == worker_login.status_code == 200
    assert admin_login.json()["user"]["role"] == "admin"
    assert worker_login.json()["user"]["role"] == "worker"
    assert client.post("/api/v1/auth/login", json={
        "email": "admin@example.com", "password": "wrong-password",
    }).status_code == 401
    registered = client.post("/api/v1/auth/register", json={
        "name": "New Customer", "email": "new.customer@example.com", "password": "password123",
    })
    assert registered.status_code == 201
    assert registered.json()["user"]["role"] == "customer"

    zone = ZoneInfo("Asia/Colombo")
    today = datetime.now(zone).date()
    start = datetime.combine(today, time(9), zone).astimezone(UTC)
    with sessions() as db:
        db.add(User(
            id="kasun", center_id="pilot", email="kasun@example.com", name="Kasun",
            role="worker", password_hash=hash_password("password123"),
        ))
        db.add(Appointment(
            reference="progress-booking", center_id="pilot", service_type_id="full", planned_bay_id="bay-1",
            starts_at=start, planned_ends_at=start + timedelta(minutes=55), status="booked",
            customer_name="Sample", contact_phone="0700000000", registration_number="BAA-1234",
            customer_id="customer",
        ))
        db.commit()

    checked_in = client.post(
        "/api/v1/centers/pilot/appointments/progress-booking/check-in", headers=worker_headers,
    )
    assert checked_in.status_code == 200, checked_in.text
    job_id = checked_in.json()["id"]
    assert checked_in.json()["estimated_completion_at"]
    delayed = client.patch(f"/api/v1/centers/pilot/jobs/{job_id}", headers=worker_headers, json={
        "status": "delayed", "assigned_worker_id": "worker", "notes": "Waiting for a part", "delay_note": "",
    })
    assert delayed.status_code == 422
    started = client.patch(f"/api/v1/centers/pilot/jobs/{job_id}", headers=worker_headers, json={
        "status": "in_service", "assigned_worker_id": "kasun", "notes": "Oil drained", "delay_note": None,
    })
    assert started.status_code == 200, started.text
    assert started.json()["assigned_worker_name"] == "Kasun"
    assert started.json()["started_at"]
    ready = client.patch(f"/api/v1/centers/pilot/jobs/{job_id}", headers=worker_headers, json={
        "status": "ready", "assigned_worker_id": "kasun", "notes": "Oil drained", "delay_note": None,
    })
    assert ready.status_code == 200
    assert ready.json()["completed_at"]
    mine = client.get("/api/v1/me/bookings", headers=customer_headers)
    assert mine.status_code == 200
    tracked = next(item for item in mine.json() if item["reference"] == "progress-booking")
    assert tracked["job_status"] == "ready"
    assert tracked["assigned_worker_name"] == "Kasun"
    assert tracked["registration_number"] == "BAA-1234"
    workers = client.get("/api/v1/centers/pilot/workers", headers=worker_headers)
    assert workers.status_code == 200
    assert {item["name"] for item in workers.json()} >= {"Worker", "Kasun", "Admin"}