import os
import sqlite3
import subprocess
import sys
from pathlib import Path


def test_initial_migration_creates_pilot(tmp_path):
    database = tmp_path / "migration.db"
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{database.as_posix()}"}
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=Path(__file__).resolve().parents[1],
        env=env,
        check=True,
    )
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT name FROM centers WHERE id = 'horana-pilot'").fetchone()
        assert connection.execute("SELECT COUNT(*) FROM bays WHERE is_active = 1").fetchone()[0] == 6
        assert connection.execute("SELECT COUNT(*) FROM service_types").fetchone()[0] == 3
        assert connection.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
        assert "customer_id" in {
            row[1] for row in connection.execute("PRAGMA table_info(appointments)")
        }