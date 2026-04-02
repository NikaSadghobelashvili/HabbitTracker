"""Tests for statistics calculators and statistics service."""

from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest

from habit_tracker.domain import Habit, HabitLog, HabitType
from habit_tracker.services import (
    BooleanStatsCalculator,
    HabitStats,
    NumericStatsCalculator,
    StatisticsService,
)


def _make_boolean_habit(habit_id: int) -> Habit:
    return Habit(
        id=habit_id,
        name="Test boolean",
        description=None,
        category=None,
        habit_type=HabitType.BOOLEAN,
        target_value=None,
        created_at=datetime.utcnow(),
    )


def _make_numeric_habit(habit_id: int) -> Habit:
    return Habit(
        id=habit_id,
        name="Test numeric",
        description=None,
        category=None,
        habit_type=HabitType.NUMERIC,
        target_value=10,
        created_at=datetime.utcnow(),
    )


def test_boolean_stats_calculator_empty_logs() -> None:
    habit = _make_boolean_habit(1)
    calculator = BooleanStatsCalculator()

    stats = calculator.calculate(habit, [])

    assert stats == HabitStats(total=0.0, current_streak=0, average=0.0)


def test_numeric_stats_calculator_basic() -> None:
    habit = _make_numeric_habit(1)
    calculator = NumericStatsCalculator()
    today = date.today()
    logs = [
        HabitLog(id=1, habit_id=1, log_date=today, boolean_value=None, numeric_value=2),
        HabitLog(
            id=2,
            habit_id=1,
            log_date=today - timedelta(days=1),
            boolean_value=None,
            numeric_value=3,
        ),
    ]

    stats = calculator.calculate(habit, logs)

    assert pytest.approx(stats.total) == 5.0
    assert stats.current_streak >= 1
    assert pytest.approx(stats.average) == 2.5


def test_statistics_service_selects_calculator() -> None:
    habit_bool = _make_boolean_habit(1)
    habit_num = _make_numeric_habit(2)
    calculators = {
        HabitType.BOOLEAN: BooleanStatsCalculator(),
        HabitType.NUMERIC: NumericStatsCalculator(),
    }
    service = StatisticsService(calculators)

    stats_bool = service.calculate(habit_bool, [])
    stats_num = service.calculate(
        habit_num,
        [
            HabitLog(
                id=1,
                habit_id=habit_num.id,
                log_date=date.today(),
                boolean_value=None,
                numeric_value=4,
            ),
        ],
    )

    assert isinstance(stats_bool, HabitStats)
    assert stats_bool.total == 0.0
    assert isinstance(stats_num, HabitStats)
    assert stats_num.total == 4.0

