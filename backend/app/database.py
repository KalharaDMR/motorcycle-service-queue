import os
from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker


def load_local_env() -> None:
    """Load .env files without overriding variables already set in the process."""
    app_dir = Path(__file__).resolve().parent
    for path in (app_dir.parents[1] / ".env", app_dir.parent / ".env"):
        if not path.is_file():
            continue
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_local_env()

database_url = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://queue:queue@localhost:5432/motorcycle_queue",
)
# Neon provides standard PostgreSQL URLs. Use the installed psycopg driver.
if database_url.startswith("postgresql://"):
    database_url = "postgresql+psycopg://" + database_url[len("postgresql://"):]
elif database_url.startswith("postgres://"):
    database_url = "postgresql+psycopg://" + database_url[len("postgres://"):]

engine = create_engine(database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)


def get_db() -> Generator[Session, None, None]:
    with SessionLocal() as db:
        yield db