from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace
from datetime import date

from ..domain import Habit, HabitLog
from .base import HabitLogRepository, HabitRepository


class SimpleIdGenerator:
    """Incremental ID generator, suitable for in-memory storage."""

    def __init__(self) -> None:
        self._current: int = 0

    def next_id(self) -> int:
        self._current += 1
        return self._current


class InMemoryHabitRepository(HabitRepository):
    """In-memory implementation of HabitRepository."""

    def __init__(self) -> None:
        self._habits: dict[int, Habit] = {}

    def add(self, habit: Habit) -> None:
        self._habits[habit.id] = habit

    def get(self, habit_id: int) -> Habit | None:
        return self._habits.get(habit_id)

    def list_all(self) -> list[Habit]:
        return list(self._habits.values())

    def update(self, habit: Habit) -> None:
        if habit.id not in self._habits:
            msg = f"Habit with id {habit.id} not found"
            raise KeyError(msg)
        self._habits[habit.id] = replace(habit)

    def delete(self, habit_id: int) -> None:
        self._habits.pop(habit_id, None)


class InMemoryHabitLogRepository(HabitLogRepository):
    """In-memory implementation of HabitLogRepository."""

    def __init__(self) -> None:
        self._logs: dict[int, HabitLog] = {}

    def add(self, log: HabitLog) -> None:
        self._logs[log.id] = log

    def list_for_habit(self, habit_id: int) -> list[HabitLog]:
        return [log for log in self._logs.values() if log.habit_id == habit_id]

    def list_for_habit_in_range(
        self,
        habit_id: int,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> Iterable[HabitLog]:
        for log in self._logs.values():
            if log.habit_id != habit_id:
                continue
            if start_date is not None and log.log_date < start_date:
                continue
            if end_date is not None and log.log_date > end_date:
                continue
            yield log


