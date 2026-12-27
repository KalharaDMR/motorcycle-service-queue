import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import get_db
from app.main import app
from app.models import Base, Bay, Center, OpeningHours, ServiceType
from datetime import time


@pytest.fixture
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine)
    with sessions() as db:
        center = Center(id="pilot", name="Pilot", time_zone="Asia/Colombo", daily_intake_limit=30)
        center.hours.append(OpeningHours(weekday=0, opens_at=time(8), closes_at=time(17)))
        center.bays.extend([Bay(number=1), Bay(number=2)])
        center.services.append(ServiceType(name="Full Service", queue_category="routine", planned_minutes=55))
        db.add(center)
        db.commit()

    def override_db():
        with sessions() as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()


def test_center_settings_can_be_updated(client):
    response = client.put("/api/v1/centers/pilot/settings", json={
        "name": "Updated center",
        "time_zone": "Asia/Colombo",
        "daily_intake_limit": 25,
        "bay_count": 3,
        "hours": [{"weekday": 1, "opens_at": "09:00", "closes_at": "16:00"}],
    })
    assert response.status_code == 200, response.text
    center = response.json()
    assert center["name"] == "Updated center"
    assert len([bay for bay in center["bays"] if bay["is_active"]]) == 3
    assert center["hours"][0]["weekday"] == 1
    assert client.get("/api/v1/centers/pilot/settings").json()["daily_intake_limit"] == 25


def test_invalid_hours_are_rejected(client):
    response = client.put("/api/v1/centers/pilot/settings", json={
        "name": "Pilot", "time_zone": "Asia/Colombo", "daily_intake_limit": 30, "bay_count": 2,
        "hours": [{"weekday": 0, "opens_at": "17:00", "closes_at": "08:00"}],
    })
    assert response.status_code == 422


def test_service_creation_and_update(client):
    response = client.post("/api/v1/centers/pilot/services", json={
        "name": "Repair", "queue_category": "repair", "planned_minutes": None, "is_active": True,
    })
    assert response.status_code == 201, response.text
    service_id = response.json()["id"]
    response = client.put(f"/api/v1/centers/pilot/services/{service_id}", json={
        "name": "General repair", "queue_category": "repair", "planned_minutes": 30, "is_active": False,
    })
    assert response.status_code == 200, response.text
    assert response.json()["is_active"] is False


def test_missing_center(client):
    assert client.get("/api/v1/centers/missing/settings").status_code == 404