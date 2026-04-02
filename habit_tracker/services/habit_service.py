from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace
from datetime import date, datetime

from ..domain import Habit, HabitLog, HabitType
from ..repositories import HabitLogRepository, HabitRepository, IdGenerator
from .statistics import (
    BooleanStatsCalculator,
    HabitStats,
    NumericStatsCalculator,
    StatisticsService,
)


class HabitNotFoundError(Exception):
    """Raised when a habit is not found."""


class HabitValidationError(ValueError):
    """Raised when habit state is invalid for the requested operation."""


class HabitService:
    """Application service coordinating habit operations."""

    def __init__(
        self,
        habit_repo: HabitRepository,
        log_repo: HabitLogRepository,
        habit_id_gen: IdGenerator,
        log_id_gen: IdGenerator,
        statistics_service: StatisticsService | None = None,
    ) -> None:
        self._habit_repo = habit_repo
        self._log_repo = log_repo
        self._habit_id_gen = habit_id_gen
        self._log_id_gen = log_id_gen
        # Allow injecting a custom statistics implementation; default to the
        # built-in strategies for each habit type.
        self._statistics = statistics_service or StatisticsService(
            {
                HabitType.BOOLEAN: BooleanStatsCalculator(),
                HabitType.NUMERIC: NumericStatsCalculator(),
            },
        )

    # Habit management

    def create_habit(
        self,
        name: str,
        description: str | None,
        category: str | None,
        habit_type: HabitType,
        target_value: float | None,
        parent_id: int | None,
    ) -> Habit:
        if parent_id is not None:
            parent = self._habit_repo.get(parent_id)
            if parent is None:
                msg = f"Parent habit {parent_id} not found"
                raise HabitNotFoundError(msg)
            if parent.habit_type is not HabitType.COMPOSITE:
                msg = "Sub-habits can only be added to composite habits"
                raise HabitValidationError(msg)
        habit = Habit(
            id=self._habit_id_gen.next_id(),
            name=name,
            description=description,
            category=category,
            habit_type=habit_type,
            target_value=target_value,
            created_at=datetime.utcnow(),
            parent_id=parent_id,
        )
        self._habit_repo.add(habit)
        return habit

    def get_habit(self, habit_id: int) -> Habit:
        habit = self._habit_repo.get(habit_id)
        if habit is None:
            msg = f"Habit {habit_id} not found"
            raise HabitNotFoundError(msg)
        return habit

    def list_habits(self) -> list[Habit]:
        return self._habit_repo.list_all()

    def update_habit(
        self,
        habit_id: int,
        *,
        name: str | None = None,
        description: str | None = None,
        category: str | None = None,
        habit_type: HabitType | None = None,
        target_value: float | None = None,
        parent_id: int | None = None,
    ) -> Habit:
        habit = self.get_habit(habit_id)
        if parent_id is not None:
            parent = self._habit_repo.get(parent_id)
            if parent is None:
                msg = f"Parent habit {parent_id} not found"
                raise HabitNotFoundError(msg)
            if parent.habit_type is not HabitType.COMPOSITE:
                msg = "Sub-habits can only be added to composite habits"
                raise HabitValidationError(msg)
        if habit_type is not None and self._has_children(habit.id):
            if habit_type is not HabitType.COMPOSITE:
                msg = "Habits with sub-habits must be composite type"
                raise HabitValidationError(msg)
        updated = replace(
            habit,
            name=name if name is not None else habit.name,
            description=description if description is not None else habit.description,
            category=category if category is not None else habit.category,
            habit_type=habit_type if habit_type is not None else habit.habit_type,
            target_value=(
                target_value if target_value is not None else habit.target_value
            ),
            parent_id=parent_id if parent_id is not None else habit.parent_id,
        )
        self._habit_repo.update(updated)
        return updated

    def delete_habit(self, habit_id: int) -> None:
        # For simplicity, deleting a parent does not cascade; that could be extended.
        if self._habit_repo.get(habit_id) is None:
            msg = f"Habit {habit_id} not found"
            raise HabitNotFoundError(msg)
        self._habit_repo.delete(habit_id)

    def add_subhabit(
        self,
        parent_id: int,
        name: str,
        description: str | None,
        category: str | None,
        habit_type: HabitType,
        target_value: float | None,
    ) -> Habit:
        return self.create_habit(
            name=name,
            description=description,
            category=category,
            habit_type=habit_type,
            target_value=target_value,
            parent_id=parent_id,
        )

    # Logging

    def add_log(
        self,
        habit_id: int,
        log_date: date,
        boolean_value: bool | None,
        numeric_value: float | None,
    ) -> HabitLog:
        habit = self.get_habit(habit_id)
        if habit.habit_type is HabitType.COMPOSITE:
            msg = (
                "Composite habits derive completion from sub-habits; "
                "direct logs are not allowed"
            )
            raise HabitValidationError(msg)
        if habit.habit_type is HabitType.BOOLEAN:
            if boolean_value is None:
                msg = "Boolean habit requires boolean_value"
                raise ValueError(msg)
            numeric_value = None
        else:
            if numeric_value is None:
                msg = "Numeric habit requires numeric_value"
                raise ValueError(msg)
            boolean_value = None
        log = HabitLog(
            id=self._log_id_gen.next_id(),
            habit_id=habit.id,
            log_date=log_date,
            boolean_value=boolean_value,
            numeric_value=numeric_value,
        )
        self._log_repo.add(log)
        return log

    def list_logs(
        self,
        habit_id: int,
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[HabitLog]:
        """List logs for a habit, optionally within a date range."""
        self.get_habit(habit_id)
        if start_date is None and end_date is None:
            return self._log_repo.list_for_habit(habit_id)
        return list(
            self._log_repo.list_for_habit_in_range(
                habit_id,
                start_date=start_date,
                end_date=end_date,
            ),
        )

    # Statistics

    def calculate_stats(self, habit_id: int) -> HabitStats:
        """Calculate statistics for the given habit using the statistics service."""
        habit = self.get_habit(habit_id)
        if habit.habit_type is HabitType.COMPOSITE:
            synthetic_logs = list(self._build_composite_logs(habit))
            calculator = BooleanStatsCalculator()
            return calculator.calculate(habit, synthetic_logs)
        logs = list(self._log_repo.list_for_habit_in_range(habit_id))
        return self._statistics.calculate(habit, logs)

    # Internal helpers

    def _has_children(self, habit_id: int) -> bool:
        return any(h.parent_id == habit_id for h in self._habit_repo.list_all())

    def _build_composite_logs(self, habit: Habit) -> Iterable[HabitLog]:
        """Derive boolean logs for a composite habit based on child completions."""
        children = [h for h in self._habit_repo.list_all() if h.parent_id == habit.id]
        if not children:
            return []

        child_logs_by_habit: dict[int, dict[date, HabitLog]] = {}
        all_dates: set[date] = set()

        for child in children:
            logs = list(self._log_repo.list_for_habit_in_range(child.id))
            per_date = {log.log_date: log for log in logs}
            child_logs_by_habit[child.id] = per_date
            all_dates.update(per_date.keys())

        synthetic_logs: list[HabitLog] = []
        for log_date in sorted(all_dates):
            all_done = True
            for child in children:
                log = child_logs_by_habit[child.id].get(log_date)
                if log is None:
                    all_done = False
                    break
                done = (
                    log.boolean_value
                    if child.habit_type is HabitType.BOOLEAN
                    else (log.numeric_value or 0) > 0
                )
                if not done:
                    all_done = False
                    break
            synthetic_logs.append(
                HabitLog(
                    id=-1,
                    habit_id=habit.id,
                    log_date=log_date,
                    boolean_value=all_done,
                    numeric_value=None,
                ),
            )
        return synthetic_logs


