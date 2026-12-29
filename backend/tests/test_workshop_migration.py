import os
import sqlite3
import subprocess
import sys
from pathlib import Path


def test_walkin_migration(tmp_path):
    database = tmp_path / "workshop.db"
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "DATABASE_URL": f"sqlite:///{database.as_posix()}"},
        check=True,
    )
    with sqlite3.connect(database) as db:
        columns = {row[1]: row for row in db.execute("PRAGMA table_info(service_jobs)")}
        assert columns["appointment_id"][3] == 0
        assert "registration_number" in columns
        assert db.execute("SELECT name FROM sqlite_master WHERE name = 'bay_assignments'").fetchone()
def test_walkin_migration_preserves_existing_jobs(tmp_path):
    database = tmp_path / "existing.db"
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{database.as_posix()}"}
    command = [sys.executable, "-m", "alembic", "upgrade"]
    backend = Path(__file__).resolve().parents[1]
    subprocess.run([*command, "007_job_events"], cwd=backend, env=env, check=True)
    with sqlite3.connect(database) as db:
        db.execute(
            "INSERT INTO appointments (id, reference, center_id, service_type_id, planned_bay_id, "
            "starts_at, planned_ends_at, status, customer_name, contact_phone, registration_number) "
            "VALUES ('a1', 'ref1', 'horana-pilot', 'horana-full', 'horana-bay-1', "
            "'2027-01-05 08:00:00', '2027-01-05 09:00:00', 'checked_in', 'Sample', '0700000000', 'ABC-123')"
        )
        db.execute(
            "INSERT INTO service_jobs (id, center_id, appointment_id, service_date, queue_category, "
            "queue_number, status, checked_in_at) VALUES "
            "('j1', 'horana-pilot', 'a1', '2027-01-05', 'routine', 1, 'waiting', '2027-01-05 08:00:00')"
        )
        db.execute(
            "INSERT INTO job_events (id, job_id, event_type, occurred_at) "
            "VALUES ('e1', 'j1', 'status_changed', '2027-01-05 08:00:00')"
        )
    subprocess.run([*command, "head"], cwd=backend, env=env, check=True)
    with sqlite3.connect(database) as db:
        assert db.execute("SELECT appointment_id FROM service_jobs WHERE id = 'j1'").fetchone() == ("a1",)
        assert db.execute("SELECT job_id FROM job_events WHERE id = 'e1'").fetchone() == ("j1",)