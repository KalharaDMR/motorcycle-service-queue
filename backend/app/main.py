from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.appointments import router as appointments_router
from app.auth import admin_router, ensure_bootstrap_admin, router as auth_router
from app.centers import router as centers_router
from app.database import engine
from app.reception import router as reception_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_bootstrap_admin()
    yield


app = FastAPI(title="Motorcycle Service Queue", version="0.2.0", lifespan=lifespan)
app.include_router(centers_router)
app.include_router(appointments_router)
app.include_router(reception_router)
app.include_router(auth_router)
app.include_router(admin_router)


@app.get("/api/v1/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/v1/ready")
def ready() -> dict[str, str]:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "ready"}