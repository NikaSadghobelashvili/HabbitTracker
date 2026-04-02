"""Tests for in-memory repository implementations."""

from __future__ import annotations

from datetime import date, datetime

import pytest

from habit_tracker.domain import Habit, HabitLog, HabitType
from habit_tracker.repositories import (
    InMemoryHabitLogRepository,
    InMemoryHabitRepository,
    SimpleIdGenerator,
)

# SimpleIdGenerator tests


def test_simple_id_generator_starts_at_zero() -> None:
    """Test that SimpleIdGenerator starts at 0."""
    generator = SimpleIdGenerator()
    assert generator._current == 0


def test_simple_id_generator_increments() -> None:
    """Test that SimpleIdGenerator generates sequential IDs."""
    generator = SimpleIdGenerator()

    assert generator.next_id() == 1
    assert generator.next_id() == 2
    assert generator.next_id() == 3


def test_simple_id_generator_multiple_instances_independent() -> None:
    """Test that multiple generators are independent."""
    gen1 = SimpleIdGenerator()
    gen2 = SimpleIdGenerator()

    assert gen1.next_id() == 1
    assert gen2.next_id() == 1
    assert gen1.next_id() == 2


# InMemoryHabitRepository tests


def test_in_memory_habit_repo_add_and_get() -> None:
    """Test adding and retrieving a habit."""
    repo = InMemoryHabitRepository()
    habit = Habit(
        id=1,
        name="Test Habit",
        description="Test",
        category="Test",
        habit_type=HabitType.BOOLEAN,
        target_value=None,
        created_at=datetime.utcnow(),
    )

    repo.add(habit)
    retrieved = repo.get(1)

    assert retrieved is not None
    assert retrieved.id == 1
    assert retrieved.name == "Test Habit"


def test_in_memory_habit_repo_get_nonexistent() -> None:
    """Test retrieving a non-existent habit returns None."""
    repo = InMemoryHabitRepository()

    assert repo.get(999) is None


def test_in_memory_habit_repo_list_all_empty() -> None:
    """Test listing habits from an empty repository."""
    repo = InMemoryHabitRepository()

    habits = repo.list_all()

    assert habits == []


def test_in_memory_habit_repo_list_all_multiple() -> None:
    """Test listing multiple habits."""
    repo = InMemoryHabitRepository()
    habit1 = Habit(
        id=1,
        name="Habit 1",
        description=None,
        category=None,
        habit_type=HabitType.BOOLEAN,
        target_value=None,
        created_at=datetime.utcnow(),
    )
    habit2 = Habit(
        id=2,
        name="Habit 2",
        description=None,
        category=None,
        habit_type=HabitType.NUMERIC,
        target_value=10.0,
        created_at=datetime.utcnow(),
    )

    repo.add(habit1)
    repo.add(habit2)
    habits = repo.list_all()

    assert len(habits) == 2
    assert habit1 in habits
    assert habit2 in habits


def test_in_memory_habit_repo_update_existing() -> None:
    """Test updating an existing habit."""
    repo = InMemoryHabitRepository()
    habit = Habit(
        id=1,
        name="Original",
        description=None,
        category=None,
        habit_type=HabitType.BOOLEAN,
        target_value=None,
        created_at=datetime.utcnow(),
    )
    repo.add(habit)

    updated_habit = Habit(
        id=1,
        name="Updated",
        description="New description",
        category="Updated",
        habit_type=HabitType.BOOLEAN,
        target_value=None,
        created_at=habit.created_at,
    )
    repo.update(updated_habit)

    retrieved = repo.get(1)
    assert retrieved is not None
    assert retrieved.name == "Updated"
    assert retrieved.description == "New description"


def test_in_memory_habit_repo_update_nonexistent_raises() -> None:
    """Test updating a non-existent habit raises KeyError."""
    repo = InMemoryHabitRepository()
    habit = Habit(
        id=999,
        name="Nonexistent",
        description=None,
        category=None,
        habit_type=HabitType.BOOLEAN,
        target_value=None,
        created_at=datetime.utcnow(),
    )

    with pytest.raises(KeyError):
        repo.update(habit)


def test_in_memory_habit_repo_delete_existing() -> None:
    """Test deleting an existing habit."""
    repo = InMemoryHabitRepository()
    habit = Habit(
        id=1,
        name="To Delete",
        description=None,
        category=None,
        habit_type=HabitType.BOOLEAN,
        target_value=None,
        created_at=datetime.utcnow(),
    )
    repo.add(habit)

    repo.delete(1)

    assert repo.get(1) is None
    assert len(repo.list_all()) == 0


def test_in_memory_habit_repo_delete_nonexistent_is_safe() -> None:
    """Test deleting a non-existent habit doesn't raise error."""
    repo = InMemoryHabitRepository()

    repo.delete(999)  # Should not raise

    assert repo.get(999) is None


# InMemoryHabitLogRepository tests


def test_in_memory_log_repo_add_and_list() -> None:
    """Test adding logs and listing them."""
    repo = InMemoryHabitLogRepository()
    log = HabitLog(
        id=1,
        habit_id=10,
        log_date=date.today(),
        boolean_value=True,
        numeric_value=None,
    )

    repo.add(log)
    logs = repo.list_for_habit(10)

    assert len(logs) == 1
    assert logs[0].id == 1
    assert logs[0].habit_id == 10


def test_in_memory_log_repo_list_for_habit_empty() -> None:
    """Test listing logs for a habit with no logs."""
    repo = InMemoryHabitLogRepository()

    logs = repo.list_for_habit(999)

    assert logs == []


def test_in_memory_log_repo_list_for_habit_filters_by_habit_id() -> None:
    """Test that listing logs filters by habit_id."""
    repo = InMemoryHabitLogRepository()
    log1 = HabitLog(
        id=1,
        habit_id=10,
        log_date=date.today(),
        boolean_value=True,
        numeric_value=None,
    )
    log2 = HabitLog(
        id=2,
        habit_id=20,
        log_date=date.today(),
        boolean_value=True,
        numeric_value=None,
    )
    log3 = HabitLog(
        id=3,
        habit_id=10,
        log_date=date.today(),
        boolean_value=False,
        numeric_value=None,
    )

    repo.add(log1)
    repo.add(log2)
    repo.add(log3)

    logs_for_10 = repo.list_for_habit(10)
    logs_for_20 = repo.list_for_habit(20)

    assert len(logs_for_10) == 2
    assert log1 in logs_for_10
    assert log3 in logs_for_10
    assert len(logs_for_20) == 1
    assert log2 in logs_for_20


def test_in_memory_log_repo_list_in_range_no_filters() -> None:
    """Test listing logs with no date filters."""
    repo = InMemoryHabitLogRepository()
    today = date.today()
    log1 = HabitLog(
        id=1, habit_id=10, log_date=today, boolean_value=True, numeric_value=None
    )
    log2 = HabitLog(
        id=2, habit_id=10, log_date=today, boolean_value=True, numeric_value=None
    )

    repo.add(log1)
    repo.add(log2)

    logs = list(repo.list_for_habit_in_range(10))

    assert len(logs) == 2


def test_in_memory_log_repo_list_in_range_with_start_date() -> None:
    """Test listing logs with start_date filter."""
    from datetime import timedelta

    repo = InMemoryHabitLogRepository()
    today = date.today()
    yesterday = today - timedelta(days=1)
    two_days_ago = today - timedelta(days=2)

    log1 = HabitLog(
        id=1, habit_id=10, log_date=two_days_ago, boolean_value=True, numeric_value=None
    )
    log2 = HabitLog(
        id=2, habit_id=10, log_date=yesterday, boolean_value=True, numeric_value=None
    )
    log3 = HabitLog(
        id=3, habit_id=10, log_date=today, boolean_value=True, numeric_value=None
    )

    repo.add(log1)
    repo.add(log2)
    repo.add(log3)

    logs = list(repo.list_for_habit_in_range(10, start_date=yesterday))

    assert len(logs) == 2
    assert log2 in logs
    assert log3 in logs
    assert log1 not in logs


def test_in_memory_log_repo_list_in_range_with_end_date() -> None:
    """Test listing logs with end_date filter."""
    from datetime import timedelta

    repo = InMemoryHabitLogRepository()
    today = date.today()
    yesterday = today - timedelta(days=1)
    two_days_ago = today - timedelta(days=2)

    log1 = HabitLog(
        id=1, habit_id=10, log_date=two_days_ago, boolean_value=True, numeric_value=None
    )
    log2 = HabitLog(
        id=2, habit_id=10, log_date=yesterday, boolean_value=True, numeric_value=None
    )
    log3 = HabitLog(
        id=3, habit_id=10, log_date=today, boolean_value=True, numeric_value=None
    )

    repo.add(log1)
    repo.add(log2)
    repo.add(log3)

    logs = list(repo.list_for_habit_in_range(10, end_date=yesterday))

    assert len(logs) == 2
    assert log1 in logs
    assert log2 in logs
    assert log3 not in logs


def test_in_memory_log_repo_list_in_range_with_both_dates() -> None:
    """Test listing logs with both start_date and end_date filters."""
    from datetime import timedelta

    repo = InMemoryHabitLogRepository()
    today = date.today()
    yesterday = today - timedelta(days=1)
    two_days_ago = today - timedelta(days=2)
    three_days_ago = today - timedelta(days=3)

    log1 = HabitLog(
        id=1,
        habit_id=10,
        log_date=three_days_ago,
        boolean_value=True,
        numeric_value=None,
    )
    log2 = HabitLog(
        id=2,
        habit_id=10,
        log_date=two_days_ago,
        boolean_value=True,
        numeric_value=None,
    )
    log3 = HabitLog(
        id=3, habit_id=10, log_date=yesterday, boolean_value=True, numeric_value=None
    )
    log4 = HabitLog(
        id=4, habit_id=10, log_date=today, boolean_value=True, numeric_value=None
    )

    repo.add(log1)
    repo.add(log2)
    repo.add(log3)
    repo.add(log4)

    logs = list(
        repo.list_for_habit_in_range(10, start_date=two_days_ago, end_date=yesterday)
    )

    assert len(logs) == 2
    assert log2 in logs
    assert log3 in logs
    assert log1 not in logs
    assert log4 not in logs


def test_in_memory_log_repo_list_in_range_filters_by_habit_id() -> None:
    """Test that date range filtering also respects habit_id."""
    repo = InMemoryHabitLogRepository()
    today = date.today()

    log1 = HabitLog(
        id=1, habit_id=10, log_date=today, boolean_value=True, numeric_value=None
    )
    log2 = HabitLog(
        id=2, habit_id=20, log_date=today, boolean_value=True, numeric_value=None
    )

    repo.add(log1)
    repo.add(log2)

    logs = list(repo.list_for_habit_in_range(10))

    assert len(logs) == 1
    assert log1 in logs
    assert log2 not in logs

