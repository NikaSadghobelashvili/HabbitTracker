from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable
from datetime import date
from typing import Protocol

from ..domain import Habit, HabitLog


class HabitRepository(ABC):
    """Repository port for managing habits."""

    @abstractmethod
    def add(self, habit: Habit) -> None:
        raise NotImplementedError

    @abstractmethod
    def get(self, habit_id: int) -> Habit | None:
        raise NotImplementedError

    @abstractmethod
    def list_all(self) -> list[Habit]:
        raise NotImplementedError

    @abstractmethod
    def update(self, habit: Habit) -> None:
        raise NotImplementedError

    @abstractmethod
    def delete(self, habit_id: int) -> None:
        raise NotImplementedError


class HabitLogRepository(ABC):
    """Repository port for managing habit logs."""

    @abstractmethod
    def add(self, log: HabitLog) -> None:
        raise NotImplementedError

    @abstractmethod
    def list_for_habit(self, habit_id: int) -> list[HabitLog]:
        raise NotImplementedError

    @abstractmethod
    def list_for_habit_in_range(
        self,
        habit_id: int,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> Iterable[HabitLog]:
        raise NotImplementedError


class IdGenerator(Protocol):
    """Protocol for ID generation strategy."""

    def next_id(self) -> int:  # pragma: no cover - trivial
        ...


