from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field

from .domain import HabitType


class HabitBase(BaseModel):
    name: str = Field(..., min_length=1)
    description: str | None = None
    category: str | None = None
    habit_type: HabitType
    target_value: float | None = Field(default=None, ge=0)


class HabitCreate(HabitBase):
    parent_id: int | None = None


class HabitUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    category: str | None = None
    habit_type: HabitType | None = None
    target_value: float | None = Field(default=None, ge=0)
    parent_id: int | None = None


class HabitResponse(HabitBase):
    id: int
    created_at: datetime
    parent_id: int | None = None

    class Config:
        from_attributes = True


class HabitLogCreate(BaseModel):
    log_date: date
    boolean_value: bool | None = None
    numeric_value: float | None = Field(default=None, ge=0)


class HabitLogResponse(BaseModel):
    id: int
    habit_id: int
    log_date: date
    boolean_value: bool | None = None
    numeric_value: float | None = None

    class Config:
        from_attributes = True


class HabitStatsResponse(BaseModel):
    total: float
    current_streak: int
    average: float


