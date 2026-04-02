"""Tests for HabitService business logic."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from habit_tracker.domain import HabitType
from habit_tracker.repositories import (
    InMemoryHabitLogRepository,
    InMemoryHabitRepository,
    SimpleIdGenerator,
)
from habit_tracker.services import (
    HabitNotFoundError,
    HabitService,
    HabitValidationError,
)


def test_habit_service_create_get_update_delete_and_not_found() -> None:
    habit_repo = InMemoryHabitRepository()
    log_repo = InMemoryHabitLogRepository()
    habit_id_gen = SimpleIdGenerator()
    log_id_gen = SimpleIdGenerator()
    service = HabitService(habit_repo, log_repo, habit_id_gen, log_id_gen)

    created = service.create_habit(
        name="Read",
        description="Read a book",
        category="Learning",
        habit_type=HabitType.BOOLEAN,
        target_value=None,
        parent_id=None,
    )
    fetched = service.get_habit(created.id)
    assert fetched.name == "Read"

    updated = service.update_habit(
        created.id,
        name="Read more",
        description="Read a lot",
        category="Updated",
        habit_type=HabitType.BOOLEAN,
        target_value=None,
        parent_id=None,
    )
    assert updated.name == "Read more"

    with pytest.raises(HabitNotFoundError):
        service.get_habit(9999)

    service.delete_habit(created.id)
    with pytest.raises(HabitNotFoundError):
        service.get_habit(created.id)


def test_subhabit_requires_composite_parent_and_no_logs_for_composite() -> None:
    habit_repo = InMemoryHabitRepository()
    log_repo = InMemoryHabitLogRepository()
    habit_id_gen = SimpleIdGenerator()
    log_id_gen = SimpleIdGenerator()
    service = HabitService(habit_repo, log_repo, habit_id_gen, log_id_gen)

    parent = service.create_habit(
        name="Parent",
        description=None,
        category=None,
        habit_type=HabitType.BOOLEAN,
        target_value=None,
        parent_id=None,
    )

    with pytest.raises(HabitValidationError):
        service.add_subhabit(
            parent_id=parent.id,
            name="Child",
            description=None,
            category=None,
            habit_type=HabitType.BOOLEAN,
            target_value=None,
        )

    composite = service.create_habit(
        name="Composite",
        description=None,
        category=None,
        habit_type=HabitType.COMPOSITE,
        target_value=None,
        parent_id=None,
    )

    child = service.add_subhabit(
        parent_id=composite.id,
        name="Child",
        description=None,
        category=None,
        habit_type=HabitType.BOOLEAN,
        target_value=None,
    )
    assert child.parent_id == composite.id

    with pytest.raises(HabitValidationError):
        service.add_log(
            habit_id=composite.id,
            log_date=date.today(),
            boolean_value=True,
            numeric_value=None,
        )


def test_habit_service_add_log_validation() -> None:
    habit_repo = InMemoryHabitRepository()
    log_repo = InMemoryHabitLogRepository()
    habit_id_gen = SimpleIdGenerator()
    log_id_gen = SimpleIdGenerator()
    service = HabitService(habit_repo, log_repo, habit_id_gen, log_id_gen)

    boolean_habit = service.create_habit(
        name="Meditate",
        description=None,
        category=None,
        habit_type=HabitType.BOOLEAN,
        target_value=None,
        parent_id=None,
    )
    numeric_habit = service.create_habit(
        name="Run",
        description=None,
        category=None,
        habit_type=HabitType.NUMERIC,
        target_value=5,
        parent_id=None,
    )

    # Boolean habit requires boolean_value
    with pytest.raises(ValueError):
        service.add_log(
            habit_id=boolean_habit.id,
            log_date=date.today(),
            boolean_value=None,
            numeric_value=None,
        )

    # Numeric habit requires numeric_value
    with pytest.raises(ValueError):
        service.add_log(
            habit_id=numeric_habit.id,
            log_date=date.today(),
            boolean_value=None,
            numeric_value=None,
        )

    # Valid cases succeed
    log1 = service.add_log(
        habit_id=boolean_habit.id,
        log_date=date.today(),
        boolean_value=True,
        numeric_value=None,
    )
    assert log1.boolean_value is True

    log2 = service.add_log(
        habit_id=numeric_habit.id,
        log_date=date.today(),
        boolean_value=None,
        numeric_value=3.0,
    )
    assert log2.numeric_value == 3.0


def test_habit_service_stats_no_logs_and_with_logs() -> None:
    habit_repo = InMemoryHabitRepository()
    log_repo = InMemoryHabitLogRepository()
    habit_id_gen = SimpleIdGenerator()
    log_id_gen = SimpleIdGenerator()
    service = HabitService(habit_repo, log_repo, habit_id_gen, log_id_gen)

    habit = service.create_habit(
        name="Walk",
        description=None,
        category=None,
        habit_type=HabitType.NUMERIC,
        target_value=5,
        parent_id=None,
    )

    stats_empty = service.calculate_stats(habit.id)
    assert stats_empty.total == 0.0
    assert stats_empty.current_streak == 0
    assert stats_empty.average == 0.0

    today = date.today()
    service.add_log(
        habit_id=habit.id,
        log_date=today,
        boolean_value=None,
        numeric_value=2.0,
    )
    service.add_log(
        habit_id=habit.id,
        log_date=today - timedelta(days=1),
        boolean_value=None,
        numeric_value=3.0,
    )

    stats = service.calculate_stats(habit.id)
    assert pytest.approx(stats.total) == 5.0
    assert stats.current_streak >= 1
    assert pytest.approx(stats.average) == 2.5


def test_composite_stats_aggregates_children() -> None:
    habit_repo = InMemoryHabitRepository()
    log_repo = InMemoryHabitLogRepository()
    habit_id_gen = SimpleIdGenerator()
    log_id_gen = SimpleIdGenerator()
    service = HabitService(habit_repo, log_repo, habit_id_gen, log_id_gen)

    composite = service.create_habit(
        name="Routine",
        description=None,
        category=None,
        habit_type=HabitType.COMPOSITE,
        target_value=None,
        parent_id=None,
    )
    child_bool = service.add_subhabit(
        parent_id=composite.id,
        name="Bool child",
        description=None,
        category=None,
        habit_type=HabitType.BOOLEAN,
        target_value=None,
    )
    child_num = service.add_subhabit(
        parent_id=composite.id,
        name="Num child",
        description=None,
        category=None,
        habit_type=HabitType.NUMERIC,
        target_value=1,
    )

    today = date.today()
    # Both children complete today
    service.add_log(
        habit_id=child_bool.id,
        log_date=today,
        boolean_value=True,
        numeric_value=None,
    )
    service.add_log(
        habit_id=child_num.id,
        log_date=today,
        boolean_value=None,
        numeric_value=2.0,
    )
    # Only one child completed yesterday -> composite incomplete that day
    service.add_log(
        habit_id=child_bool.id,
        log_date=today - timedelta(days=1),
        boolean_value=True,
        numeric_value=None,
    )

    stats = service.calculate_stats(composite.id)
    assert stats.total == 1.0  # only today counted complete
    assert stats.current_streak == 1
    assert stats.average == pytest.approx(1.0 / 2.0)


def test_cannot_change_composite_to_other_type_when_has_children() -> None:
    """Test that updating a composite habit with children to another type fails."""
    habit_repo = InMemoryHabitRepository()
    log_repo = InMemoryHabitLogRepository()
    habit_id_gen = SimpleIdGenerator()
    log_id_gen = SimpleIdGenerator()
    service = HabitService(habit_repo, log_repo, habit_id_gen, log_id_gen)

    composite = service.create_habit(
        name="Routine",
        description=None,
        category=None,
        habit_type=HabitType.COMPOSITE,
        target_value=None,
        parent_id=None,
    )
    service.add_subhabit(
        parent_id=composite.id,
        name="Child",
        description=None,
        category=None,
        habit_type=HabitType.BOOLEAN,
        target_value=None,
    )

    # Try to change composite to boolean - should fail
    with pytest.raises(HabitValidationError):
        service.update_habit(composite.id, habit_type=HabitType.BOOLEAN)

    # Try to change composite to numeric - should fail
    with pytest.raises(HabitValidationError):
        service.update_habit(composite.id, habit_type=HabitType.NUMERIC)


def test_composite_with_no_children_has_zero_stats() -> None:
    """Test that a composite with no children returns zero stats."""
    habit_repo = InMemoryHabitRepository()
    log_repo = InMemoryHabitLogRepository()
    habit_id_gen = SimpleIdGenerator()
    log_id_gen = SimpleIdGenerator()
    service = HabitService(habit_repo, log_repo, habit_id_gen, log_id_gen)

    composite = service.create_habit(
        name="Empty Routine",
        description=None,
        category=None,
        habit_type=HabitType.COMPOSITE,
        target_value=None,
        parent_id=None,
    )

    stats = service.calculate_stats(composite.id)
    assert stats.total == 0.0
    assert stats.current_streak == 0
    assert stats.average == 0.0


def test_composite_with_single_child() -> None:
    """Test composite behavior with only one child."""
    habit_repo = InMemoryHabitRepository()
    log_repo = InMemoryHabitLogRepository()
    habit_id_gen = SimpleIdGenerator()
    log_id_gen = SimpleIdGenerator()
    service = HabitService(habit_repo, log_repo, habit_id_gen, log_id_gen)

    composite = service.create_habit(
        name="Single Child Routine",
        description=None,
        category=None,
        habit_type=HabitType.COMPOSITE,
        target_value=None,
        parent_id=None,
    )
    child = service.add_subhabit(
        parent_id=composite.id,
        name="Only Child",
        description=None,
        category=None,
        habit_type=HabitType.BOOLEAN,
        target_value=None,
    )

    today = date.today()
    service.add_log(
        habit_id=child.id,
        log_date=today,
        boolean_value=True,
        numeric_value=None,
    )

    stats = service.calculate_stats(composite.id)
    assert stats.total == 1.0
    assert stats.current_streak == 1
    assert stats.average == 1.0


def test_composite_all_children_incomplete() -> None:
    """Test that composite is incomplete when all children are incomplete."""
    habit_repo = InMemoryHabitRepository()
    log_repo = InMemoryHabitLogRepository()
    habit_id_gen = SimpleIdGenerator()
    log_id_gen = SimpleIdGenerator()
    service = HabitService(habit_repo, log_repo, habit_id_gen, log_id_gen)

    composite = service.create_habit(
        name="Routine",
        description=None,
        category=None,
        habit_type=HabitType.COMPOSITE,
        target_value=None,
        parent_id=None,
    )
    child1 = service.add_subhabit(
        parent_id=composite.id,
        name="Child 1",
        description=None,
        category=None,
        habit_type=HabitType.BOOLEAN,
        target_value=None,
    )
    child2 = service.add_subhabit(
        parent_id=composite.id,
        name="Child 2",
        description=None,
        category=None,
        habit_type=HabitType.NUMERIC,
        target_value=1,
    )

    today = date.today()
    # Child1 incomplete (False)
    service.add_log(
        habit_id=child1.id,
        log_date=today,
        boolean_value=False,
        numeric_value=None,
    )
    # Child2 incomplete (0)
    service.add_log(
        habit_id=child2.id,
        log_date=today,
        boolean_value=None,
        numeric_value=0.0,
    )

    stats = service.calculate_stats(composite.id)
    assert stats.total == 0.0  # no complete days
    assert stats.current_streak == 0


def test_composite_mixed_completion_patterns() -> None:
    """Test composite with complex patterns over multiple days."""
    habit_repo = InMemoryHabitRepository()
    log_repo = InMemoryHabitLogRepository()
    habit_id_gen = SimpleIdGenerator()
    log_id_gen = SimpleIdGenerator()
    service = HabitService(habit_repo, log_repo, habit_id_gen, log_id_gen)

    composite = service.create_habit(
        name="Routine",
        description=None,
        category=None,
        habit_type=HabitType.COMPOSITE,
        target_value=None,
        parent_id=None,
    )
    child1 = service.add_subhabit(
        parent_id=composite.id,
        name="Child 1",
        description=None,
        category=None,
        habit_type=HabitType.BOOLEAN,
        target_value=None,
    )
    child2 = service.add_subhabit(
        parent_id=composite.id,
        name="Child 2",
        description=None,
        category=None,
        habit_type=HabitType.NUMERIC,
        target_value=1,
    )

    today = date.today()

    # Today: both complete
    service.add_log(child1.id, today, True, None)
    service.add_log(child2.id, today, None, 5.0)

    # Yesterday: both complete
    service.add_log(child1.id, today - timedelta(days=1), True, None)
    service.add_log(child2.id, today - timedelta(days=1), None, 3.0)

    # 2 days ago: only child1 complete (breaks streak)
    service.add_log(child1.id, today - timedelta(days=2), True, None)

    # 3 days ago: both complete
    service.add_log(child1.id, today - timedelta(days=3), True, None)
    service.add_log(child2.id, today - timedelta(days=3), None, 2.0)

    stats = service.calculate_stats(composite.id)
    assert stats.total == 3.0  # 3 complete days out of 4
    assert stats.current_streak == 2  # today and yesterday
    assert stats.average == pytest.approx(3.0 / 4.0)


def test_list_habits_shows_parent_child_relationships() -> None:
    """Test that listing habits properly shows parent-child relationships."""
    habit_repo = InMemoryHabitRepository()
    log_repo = InMemoryHabitLogRepository()
    habit_id_gen = SimpleIdGenerator()
    log_id_gen = SimpleIdGenerator()
    service = HabitService(habit_repo, log_repo, habit_id_gen, log_id_gen)

    parent = service.create_habit(
        name="Parent",
        description=None,
        category=None,
        habit_type=HabitType.COMPOSITE,
        target_value=None,
        parent_id=None,
    )
    child1 = service.add_subhabit(
        parent_id=parent.id,
        name="Child 1",
        description=None,
        category=None,
        habit_type=HabitType.BOOLEAN,
        target_value=None,
    )
    child2 = service.add_subhabit(
        parent_id=parent.id,
        name="Child 2",
        description=None,
        category=None,
        habit_type=HabitType.NUMERIC,
        target_value=1,
    )
    standalone = service.create_habit(
        name="Standalone",
        description=None,
        category=None,
        habit_type=HabitType.BOOLEAN,
        target_value=None,
        parent_id=None,
    )

    all_habits = service.list_habits()
    assert len(all_habits) == 4

    # Verify parent has no parent_id
    parent_habit = next(h for h in all_habits if h.id == parent.id)
    assert parent_habit.parent_id is None

    # Verify children have correct parent_id
    child1_habit = next(h for h in all_habits if h.id == child1.id)
    assert child1_habit.parent_id == parent.id

    child2_habit = next(h for h in all_habits if h.id == child2.id)
    assert child2_habit.parent_id == parent.id

    # Verify standalone has no parent
    standalone_habit = next(h for h in all_habits if h.id == standalone.id)
    assert standalone_habit.parent_id is None


def test_delete_parent_with_children() -> None:
    """Test deleting a parent habit when children exist."""
    habit_repo = InMemoryHabitRepository()
    log_repo = InMemoryHabitLogRepository()
    habit_id_gen = SimpleIdGenerator()
    log_id_gen = SimpleIdGenerator()
    service = HabitService(habit_repo, log_repo, habit_id_gen, log_id_gen)

    parent = service.create_habit(
        name="Parent",
        description=None,
        category=None,
        habit_type=HabitType.COMPOSITE,
        target_value=None,
        parent_id=None,
    )
    child = service.add_subhabit(
        parent_id=parent.id,
        name="Child",
        description=None,
        category=None,
        habit_type=HabitType.BOOLEAN,
        target_value=None,
    )

    # Delete parent
    service.delete_habit(parent.id)

    # Verify parent is deleted
    with pytest.raises(HabitNotFoundError):
        service.get_habit(parent.id)

    # Child still exists (no cascade delete)
    child_habit = service.get_habit(child.id)
    assert child_habit.id == child.id
    assert child_habit.parent_id == parent.id  # orphaned but still references parent

