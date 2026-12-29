from decimal import Decimal
from datetime import date, datetime, time
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator


class ReadModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class HoursInput(ReadModel):
    weekday: int = Field(ge=0, le=6)
    opens_at: time
    closes_at: time

    @model_validator(mode="after")
    def check_hours(self):
        if self.opens_at >= self.closes_at:
            raise ValueError("Closing time must be after opening time")
        return self


class CenterUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    time_zone: str = Field(min_length=1, max_length=80)
    daily_intake_limit: int = Field(ge=1, le=1000)
    bay_count: int = Field(ge=1, le=100)
    hours: list[HoursInput] = Field(min_length=1, max_length=7)

    @field_validator("time_zone")
    @classmethod
    def check_time_zone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValueError("Unknown time zone") from exc
        return value

    @model_validator(mode="after")
    def check_days(self):
        if len({day.weekday for day in self.hours}) != len(self.hours):
            raise ValueError("Each weekday may appear only once")
        return self


class ServiceInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    queue_category: Literal["routine", "repair"]
    planned_minutes: int | None = Field(default=None, ge=1, le=1440)
    is_active: bool = True

    @model_validator(mode="after")
    def check_duration(self):
        if self.queue_category == "routine" and self.planned_minutes is None:
            raise ValueError("Routine services need a planned duration")
        return self


class ServiceRead(ReadModel):
    id: str
    name: str
    queue_category: str
    planned_minutes: int | None
    is_active: bool


class BayRead(ReadModel):
    id: str
    number: int
    is_active: bool


class CenterRead(ReadModel):
    id: str
    name: str
    time_zone: str
    daily_intake_limit: int
    hours: list[HoursInput]
    bays: list[BayRead]
    services: list[ServiceRead]


class AppointmentCreate(BaseModel):
    center_id: str = Field(min_length=1, max_length=64)
    service_type_id: str = Field(min_length=1, max_length=64)
    starts_at: AwareDatetime
    customer_name: str = Field(min_length=1, max_length=150)
    contact_phone: str = Field(min_length=1, max_length=30)
    registration_number: str = Field(min_length=1, max_length=40)

    @field_validator("registration_number")
    @classmethod
    def normalize_registration(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Registration number is required")
        return value


class SlotRead(BaseModel):
    starts_at: datetime
    estimated_collection_at: datetime | None


class AppointmentRead(BaseModel):
    reference: str
    center_id: str
    service_type_id: str
    service_name: str
    starts_at: datetime
    estimated_collection_at: datetime | None
    center_time_zone: str
    status: Literal["booked", "checked_in", "cancelled", "no_show"]
    registration_number: str | None = None
    assigned_worker_name: str | None = None
    job_status: Literal["waiting", "in_service", "delayed", "ready", "collected"] | None = None
    started_at: datetime | None = None
    actual_completion_at: datetime | None = None
    collected_at: datetime | None = None
    no_show_at: datetime | None = None


class AuthInput(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=128)


class RegisterInput(AuthInput):
    name: str = Field(min_length=1, max_length=150)


class GoogleAuthInput(BaseModel):
    credential: str = Field(min_length=1)


class AuthUser(ReadModel):
    id: str
    email: str
    name: str
    role: Literal["customer", "worker", "admin"]
    center_id: str | None


class AuthResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: AuthUser


class ProvisionUserInput(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    name: str = Field(min_length=1, max_length=150)
    password: str = Field(min_length=8, max_length=128)
    role: Literal["worker", "admin"]

class BoardAppointment(BaseModel):
    reference: str
    starts_at: datetime
    customer_name: str
    registration_number: str
    service_name: str
    status: str


class JobEventRead(BaseModel):
    event_type: str
    previous_value: str | None
    new_value: str | None
    note: str | None
    occurred_at: datetime


class QueueEntry(BaseModel):
    id: str
    reference: str | None
    customer_name: str
    registration_number: str
    service_name: str
    queue_category: str
    queue_number: int
    status: str
    checked_in_at: datetime
    assigned_worker_id: str | None = None
    assigned_worker_name: str | None = None
    started_at: datetime | None = None
    estimated_completion_at: datetime | None = None
    completed_at: datetime | None = None
    notes: str | None = None
    delay_note: str | None = None
    events: list[JobEventRead] = Field(default_factory=list)
    bay_id: str | None = None
    collected_at: datetime | None = None
    inspection_findings: str | None = None
    repair_quote_lkr: Decimal | None = None
    repair_decision: str | None = None
    repair_decision_at: datetime | None = None


class WalkInCreate(BaseModel):
    service_type_id: str = Field(min_length=1, max_length=64)
    customer_name: str = Field(min_length=1, max_length=150)
    contact_phone: str = Field(min_length=1, max_length=30)
    registration_number: str = Field(min_length=1, max_length=40)

    @field_validator("registration_number")
    @classmethod
    def normalize_registration(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Registration number is required")
        return value

class JobUpdate(BaseModel):
    inspection_findings: str | None = Field(default=None, max_length=2000)
    repair_quote_lkr: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    repair_decision: Literal["pending", "approved", "declined"] | None = None
    bay_id: str | None = None
    status: Literal["waiting", "in_service", "delayed", "ready", "collected"]
    assigned_worker_id: str | None = None
    notes: str | None = Field(default=None, max_length=2000)
    delay_note: str | None = Field(default=None, max_length=300)
    estimated_completion_at: AwareDatetime | None = None


class StaffMember(BaseModel):
    id: str
    name: str
    email: str
    role: Literal["worker", "admin"]


class BayState(BaseModel):
    id: str
    number: int
    job_id: str | None = None
    registration_number: str | None = None
    worker_name: str | None = None
    status: str | None = None


class WorkerTotal(BaseModel):
    worker_name: str
    collected_jobs: int
    ready_jobs: int


class DailyMetrics(BaseModel):
    ready_count: int
    collected_count: int
    average_wait_minutes: float | None
    average_service_minutes: float | None
    worker_totals: list[WorkerTotal]


class DailyBoard(BaseModel):
    date: date
    center_time_zone: str
    daily_intake_limit: int
    booked_count: int
    checked_in_count: int
    appointments: list[BoardAppointment]
    queues: list[QueueEntry]
    bays: list[BayState]
    walk_in_count: int = 0
    no_show_count: int = 0
    metrics: DailyMetrics
