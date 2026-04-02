from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, timedelta

from ..domain import Habit, HabitLog, HabitType


@dataclass(slots=True)
class HabitStats:
    """Domain DTO representing calculated statistics for a habit."""

    total: float
    current_streak: int
    average: float


class StatsCalculator:
    """Strategy interface for habit statistics calculation."""

    def calculate(self, habit: Habit, logs: Iterable[HabitLog]) -> HabitStats:
        raise NotImplementedError


class BooleanStatsCalculator(StatsCalculator):
    """Statistics calculator for boolean habits."""

    def calculate(self, habit: Habit, logs: Iterable[HabitLog]) -> HabitStats:
        log_list = list(logs)
        if not log_list:
            return HabitStats(total=0.0, current_streak=0, average=0.0)
        values = [1 for log in log_list if log.boolean_value]
        total = float(sum(values))
        avg = float(total / len(log_list)) if log_list else 0.0
        streak = _calculate_streak(habit, log_list)
        return HabitStats(total=total, current_streak=streak, average=avg)


class NumericStatsCalculator(StatsCalculator):
    """Statistics calculator for numeric habits."""

    def calculate(self, habit: Habit, logs: Iterable[HabitLog]) -> HabitStats:
        log_list = list(logs)
        if not log_list:
            return HabitStats(total=0.0, current_streak=0, average=0.0)
        values = [float(log.numeric_value or 0.0) for log in log_list]
        total = float(sum(values))
        avg = float(total / len(values)) if values else 0.0
        streak = _calculate_streak(habit, log_list)
        return HabitStats(total=total, current_streak=streak, average=avg)


class StatisticsService:
    """Service coordinating statistics calculation via strategies.

    This indirection makes it easy to plug in new HabitType calculators later.
    """

    def __init__(self, calculators: Mapping[HabitType, StatsCalculator]) -> None:
        self._calculators = dict(calculators)

    def calculate(self, habit: Habit, logs: Iterable[HabitLog]) -> HabitStats:
        calculator = self._calculators.get(habit.habit_type)
        if calculator is None:
            msg = f"No statistics calculator for habit type {habit.habit_type}"
            raise ValueError(msg)
        return calculator.calculate(habit, logs)


def _calculate_streak(habit: Habit, logs: Iterable[HabitLog]) -> int:
    """Calculate current streak up to today.

    A day counts toward the streak if the habit is marked done (boolean True
    or numeric value > 0). The streak is counted backwards from today without
    gaps.
    """

    by_date: dict[date, HabitLog] = {log.log_date: log for log in logs}
    today = date.today()
    streak = 0
    current_day = today
    while True:
        log = by_date.get(current_day)
        if log is None:
            break
        done = (
            log.boolean_value
            if habit.habit_type in (HabitType.BOOLEAN, HabitType.COMPOSITE)
            else (log.numeric_value or 0) > 0
        )
        if not done:
            break
        streak += 1
        current_day -= timedelta(days=1)
    return streak



