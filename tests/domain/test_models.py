"""Tests for domain models and types."""

from __future__ import annotations

from datetime import datetime

from habit_tracker.domain import Habit, HabitLog, HabitType


def test_habit_type_enum_values() -> None:
    """Test that HabitType enum has expected values."""
    assert HabitType.BOOLEAN.value == "boolean"
    assert HabitType.NUMERIC.value == "numeric"
    assert HabitType.COMPOSITE.value == "composite"
    assert len(list(HabitType)) == 3


def test_habit_creation_boolean() -> None:
    """Test creating a boolean habit."""
    now = datetime.utcnow()
    habit = Habit(
        id=1,
        name="Morning meditation",
        description="Meditate for 10 minutes",
        category="Health",
        habit_type=HabitType.BOOLEAN,
        target_value=None,
        created_at=now,
        parent_id=None,
    )

    assert habit.id == 1
    assert habit.name == "Morning meditation"
    assert habit.description == "Meditate for 10 minutes"
    assert habit.category == "Health"
    assert habit.habit_type == HabitType.BOOLEAN
    assert habit.target_value is None
    assert habit.created_at == now
    assert habit.parent_id is None


def test_habit_creation_numeric_with_target() -> None:
    """Test creating a numeric habit with target value."""
    now = datetime.utcnow()
    habit = Habit(
        id=2,
        name="Run",
        description="Daily running",
        category="Fitness",
        habit_type=HabitType.NUMERIC,
        target_value=5.0,
        created_at=now,
        parent_id=None,
    )

    assert habit.id == 2
    assert habit.name == "Run"
    assert habit.habit_type == HabitType.NUMERIC
    assert habit.target_value == 5.0


def test_habit_creation_composite_with_parent() -> None:
    """Test creating a composite habit and a child habit."""
    now = datetime.utcnow()
    parent = Habit(
        id=1,
        name="Morning Routine",
        description=None,
        category="Routine",
        habit_type=HabitType.COMPOSITE,
        target_value=None,
        created_at=now,
        parent_id=None,
    )

    child = Habit(
        id=2,
        name="Stretch",
        description=None,
        category="Health",
        habit_type=HabitType.BOOLEAN,
        target_value=None,
        created_at=now,
        parent_id=parent.id,
    )

    assert parent.habit_type == HabitType.COMPOSITE
    assert parent.parent_id is None
    assert child.parent_id == parent.id


def test_habit_with_minimal_fields() -> None:
    """Test creating a habit with only required fields."""
    now = datetime.utcnow()
    habit = Habit(
        id=1,
        name="Minimal habit",
        description=None,
        category=None,
        habit_type=HabitType.BOOLEAN,
        target_value=None,
        created_at=now,
    )

    assert habit.id == 1
    assert habit.name == "Minimal habit"
    assert habit.description is None
    assert habit.category is None
    assert habit.parent_id is None


def test_habit_log_creation_boolean() -> None:
    """Test creating a boolean habit log."""
    from datetime import date

    today = date.today()
    log = HabitLog(
        id=1,
        habit_id=10,
        log_date=today,
        boolean_value=True,
        numeric_value=None,
    )

    assert log.id == 1
    assert log.habit_id == 10
    assert log.log_date == today
    assert log.boolean_value is True
    assert log.numeric_value is None


def test_habit_log_creation_numeric() -> None:
    """Test creating a numeric habit log."""
    from datetime import date

    today = date.today()
    log = HabitLog(
        id=2,
        habit_id=20,
        log_date=today,
        boolean_value=None,
        numeric_value=3.5,
    )

    assert log.id == 2
    assert log.habit_id == 20
    assert log.log_date == today
    assert log.boolean_value is None
    assert log.numeric_value == 3.5


def test_habit_log_can_have_both_values_none() -> None:
    """Test that a habit log can be created with both values as None."""
    from datetime import date

    today = date.today()
    log = HabitLog(
        id=3,
        habit_id=30,
        log_date=today,
        boolean_value=None,
        numeric_value=None,
    )

    assert log.id == 3
    assert log.boolean_value is None
    assert log.numeric_value is None

