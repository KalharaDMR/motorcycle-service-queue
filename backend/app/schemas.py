from datetime import datetime, time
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
    estimated_collection_at: datetime


class AppointmentRead(BaseModel):
    reference: str
    center_id: str
    service_type_id: str
    service_name: str
    starts_at: datetime
    estimated_collection_at: datetime
    center_time_zone: str
    status: Literal["booked", "cancelled"]
