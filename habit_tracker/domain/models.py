from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum


class HabitType(str, Enum):
    BOOLEAN = "boolean"
    NUMERIC = "numeric"
    COMPOSITE = "composite"


@dataclass(slots=True)
class Habit:
    id: int
    name: str
    description: str | None
    category: str | None
    habit_type: HabitType
    target_value: float | None
    created_at: datetime
    parent_id: int | None = None


@dataclass(slots=True)
class HabitLog:
    id: int
    habit_id: int
    log_date: date
    boolean_value: bool | None
    numeric_value: float | None


