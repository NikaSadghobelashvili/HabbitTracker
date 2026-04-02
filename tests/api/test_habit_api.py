from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient

from habit_tracker.api import create_app
from habit_tracker.domain import HabitType

client = TestClient(create_app())


def test_create_and_get_habit() -> None:
    response = client.post(
        "/habits",
        json={
            "name": "Drink water",
            "description": "8 glasses",
            "category": "Health",
            "habit_type": HabitType.BOOLEAN.value,
            "target_value": None,
            "parent_id": None,
        },
    )
    assert response.status_code == 201
    habit = response.json()
    habit_id = habit["id"]

    get_resp = client.get(f"/habits/{habit_id}")
    assert get_resp.status_code == 200
    fetched = get_resp.json()
    assert fetched["name"] == "Drink water"


def test_add_log_and_stats_for_boolean_habit() -> None:
    habit_resp = client.post(
        "/habits",
        json={
            "name": "Meditate",
            "description": "",
            "category": "Health",
            "habit_type": HabitType.BOOLEAN.value,
            "target_value": None,
            "parent_id": None,
        },
    )
    habit_id = habit_resp.json()["id"]

    today = date.today().isoformat()

    log_resp = client.post(
        f"/habits/{habit_id}/logs",
        json={
            "log_date": today,
            "boolean_value": True,
            "numeric_value": None,
        },
    )
    assert log_resp.status_code == 201

    stats_resp = client.get(f"/habits/{habit_id}/stats")
    assert stats_resp.status_code == 200
    stats = stats_resp.json()
    assert stats["total"] >= 1
    assert stats["current_streak"] >= 1


def test_list_update_and_delete_habit() -> None:
    # create two habits
    client.post(
        "/habits",
        json={
            "name": "Habit A",
            "description": "",
            "category": "Test",
            "habit_type": HabitType.BOOLEAN.value,
            "target_value": None,
            "parent_id": None,
        },
    )
    create_resp = client.post(
        "/habits",
        json={
            "name": "Habit B",
            "description": "",
            "category": "Test",
            "habit_type": HabitType.NUMERIC.value,
            "target_value": 10,
            "parent_id": None,
        },
    )
    habit_id = create_resp.json()["id"]

    list_resp = client.get("/habits")
    assert list_resp.status_code == 200
    habits = list_resp.json()
    assert len(habits) >= 2

    update_resp = client.put(
        f"/habits/{habit_id}",
        json={
            "name": "Habit B updated",
            "description": "updated",
            "category": "Updated",
            "habit_type": HabitType.NUMERIC.value,
            "target_value": 20,
            "parent_id": None,
        },
    )
    assert update_resp.status_code == 200
    updated = update_resp.json()
    assert updated["name"] == "Habit B updated"
    assert updated["target_value"] == 20

    delete_resp = client.delete(f"/habits/{habit_id}")
    assert delete_resp.status_code == 204

    get_after_delete = client.get(f"/habits/{habit_id}")
    assert get_after_delete.status_code == 404


def test_subhabit_and_logs_listing() -> None:
    # parent habit
    parent_resp = client.post(
        "/habits",
        json={
            "name": "Morning routine",
            "description": "",
            "category": "Routine",
            "habit_type": HabitType.COMPOSITE.value,
            "target_value": None,
            "parent_id": None,
        },
    )
    parent_id = parent_resp.json()["id"]

    # add subhabit
    sub_resp = client.post(
        f"/habits/{parent_id}/subhabits",
        json={
            "name": "Stretch",
            "description": "",
            "category": "Health",
            "habit_type": HabitType.BOOLEAN.value,
            "target_value": None,
            "parent_id": None,
        },
    )
    assert sub_resp.status_code == 201
    subhabit = sub_resp.json()
    assert subhabit["parent_id"] == parent_id

    today = date.today()
    # add two logs on different days
    for offset in (0, 1):
        log_resp = client.post(
            f"/habits/{subhabit['id']}/logs",
            json={
                "log_date": (today - timedelta(days=offset)).isoformat(),
                "boolean_value": True,
                "numeric_value": None,
            },
        )
        assert log_resp.status_code == 201

    # list all logs
    logs_resp = client.get(f"/habits/{subhabit['id']}/logs")
    assert logs_resp.status_code == 200
    logs = logs_resp.json()
    assert len(logs) == 2

    # filter logs by date range (only today)
    logs_today_resp = client.get(
        f"/habits/{subhabit['id']}/logs",
        params={"start_date": today.isoformat(), "end_date": today.isoformat()},
    )
    assert logs_today_resp.status_code == 200
    logs_today = logs_today_resp.json()
    assert len(logs_today) == 1


def test_subhabit_requires_composite_parent() -> None:
    parent_resp = client.post(
        "/habits",
        json={
            "name": "Parent boolean",
            "description": "",
            "category": "Routine",
            "habit_type": HabitType.BOOLEAN.value,
            "target_value": None,
            "parent_id": None,
        },
    )
    parent_id = parent_resp.json()["id"]

    sub_resp = client.post(
        f"/habits/{parent_id}/subhabits",
        json={
            "name": "Child",
            "description": "",
            "category": "Health",
            "habit_type": HabitType.BOOLEAN.value,
            "target_value": None,
            "parent_id": None,
        },
    )
    assert sub_resp.status_code == 400


def test_get_missing_habit_returns_404() -> None:
    resp = client.get("/habits/999999")
    assert resp.status_code == 404


def test_add_log_with_invalid_payload_returns_400() -> None:
    habit_resp = client.post(
        "/habits",
        json={
            "name": "Time habit",
            "description": "",
            "category": "Test",
            "habit_type": HabitType.NUMERIC.value,
            "target_value": 10,
            "parent_id": None,
        },
    )
    habit_id = habit_resp.json()["id"]

    # Missing numeric_value for numeric habit should result in 400 from the
    # service validation logic.
    log_resp = client.post(
        f"/habits/{habit_id}/logs",
        json={
            "log_date": date.today().isoformat(),
            "boolean_value": None,
            "numeric_value": None,
        },
    )
    assert log_resp.status_code == 400


def test_add_log_to_composite_disallowed() -> None:
    parent_resp = client.post(
        "/habits",
        json={
            "name": "Composite parent",
            "description": "",
            "category": "Routine",
            "habit_type": HabitType.COMPOSITE.value,
            "target_value": None,
            "parent_id": None,
        },
    )
    parent_id = parent_resp.json()["id"]

    resp = client.post(
        f"/habits/{parent_id}/logs",
        json={
            "log_date": date.today().isoformat(),
            "boolean_value": True,
            "numeric_value": None,
        },
    )
    assert resp.status_code == 400


def test_create_habit_with_parent_id_directly() -> None:
    """Test creating a habit with parent_id directly via POST /habits."""
    # Create composite parent
    parent_resp = client.post(
        "/habits",
        json={
            "name": "Parent Routine",
            "description": "",
            "category": "Routine",
            "habit_type": HabitType.COMPOSITE.value,
            "target_value": None,
            "parent_id": None,
        },
    )
    parent_id = parent_resp.json()["id"]

    # Create child directly with parent_id
    child_resp = client.post(
        "/habits",
        json={
            "name": "Direct Child",
            "description": "",
            "category": "Health",
            "habit_type": HabitType.BOOLEAN.value,
            "target_value": None,
            "parent_id": parent_id,
        },
    )
    assert child_resp.status_code == 201
    child = child_resp.json()
    assert child["parent_id"] == parent_id


def test_create_child_with_nonexistent_parent() -> None:
    """Test creating a child with a non-existent parent returns 404."""
    resp = client.post(
        "/habits",
        json={
            "name": "Orphan",
            "description": "",
            "category": "Health",
            "habit_type": HabitType.BOOLEAN.value,
            "target_value": None,
            "parent_id": 999999,
        },
    )
    assert resp.status_code == 404


def test_update_composite_to_boolean_with_children_fails() -> None:
    """Test updating composite habit type to boolean when it has children fails."""
    # Create composite with child
    parent_resp = client.post(
        "/habits",
        json={
            "name": "Routine",
            "description": "",
            "category": "Routine",
            "habit_type": HabitType.COMPOSITE.value,
            "target_value": None,
            "parent_id": None,
        },
    )
    parent_id = parent_resp.json()["id"]

    client.post(
        f"/habits/{parent_id}/subhabits",
        json={
            "name": "Child",
            "description": "",
            "category": "Health",
            "habit_type": HabitType.BOOLEAN.value,
            "target_value": None,
            "parent_id": None,
        },
    )

    # Try to update parent type to boolean
    update_resp = client.put(
        f"/habits/{parent_id}",
        json={
            "name": "Updated Routine",
            "description": "",
            "category": "Routine",
            "habit_type": HabitType.BOOLEAN.value,
            "target_value": None,
            "parent_id": None,
        },
    )
    assert update_resp.status_code == 400


def test_composite_stats_with_multiple_children() -> None:
    """Test composite stats endpoint with multiple children."""
    # Create composite parent
    parent_resp = client.post(
        "/habits",
        json={
            "name": "Morning Routine",
            "description": "",
            "category": "Routine",
            "habit_type": HabitType.COMPOSITE.value,
            "target_value": None,
            "parent_id": None,
        },
    )
    parent_id = parent_resp.json()["id"]

    # Add two children
    child1_resp = client.post(
        f"/habits/{parent_id}/subhabits",
        json={
            "name": "Meditate",
            "description": "",
            "category": "Health",
            "habit_type": HabitType.BOOLEAN.value,
            "target_value": None,
            "parent_id": None,
        },
    )
    child1_id = child1_resp.json()["id"]

    child2_resp = client.post(
        f"/habits/{parent_id}/subhabits",
        json={
            "name": "Run",
            "description": "",
            "category": "Health",
            "habit_type": HabitType.NUMERIC.value,
            "target_value": 5,
            "parent_id": None,
        },
    )
    child2_id = child2_resp.json()["id"]

    today = date.today()

    # Both children complete today
    client.post(
        f"/habits/{child1_id}/logs",
        json={
            "log_date": today.isoformat(),
            "boolean_value": True,
            "numeric_value": None,
        },
    )
    client.post(
        f"/habits/{child2_id}/logs",
        json={
            "log_date": today.isoformat(),
            "boolean_value": None,
            "numeric_value": 3.0,
        },
    )

    # Only child1 complete yesterday
    client.post(
        f"/habits/{child1_id}/logs",
        json={
            "log_date": (today - timedelta(days=1)).isoformat(),
            "boolean_value": True,
            "numeric_value": None,
        },
    )

    # Get composite stats
    stats_resp = client.get(f"/habits/{parent_id}/stats")
    assert stats_resp.status_code == 200
    stats = stats_resp.json()

    assert stats["total"] == 1.0  # only today both complete
    assert stats["current_streak"] == 1
    assert stats["average"] > 0


def test_list_habits_includes_composite_and_children() -> None:
    """Test that listing habits returns composite parents and their children."""
    # Create composite with children
    parent_resp = client.post(
        "/habits",
        json={
            "name": "Evening Routine",
            "description": "",
            "category": "Routine",
            "habit_type": HabitType.COMPOSITE.value,
            "target_value": None,
            "parent_id": None,
        },
    )
    parent_id = parent_resp.json()["id"]

    client.post(
        f"/habits/{parent_id}/subhabits",
        json={
            "name": "Read",
            "description": "",
            "category": "Learning",
            "habit_type": HabitType.BOOLEAN.value,
            "target_value": None,
            "parent_id": None,
        },
    )

    # List all habits
    list_resp = client.get("/habits")
    assert list_resp.status_code == 200
    habits = list_resp.json()

    # Find parent and child
    parent_in_list = next((h for h in habits if h["id"] == parent_id), None)
    assert parent_in_list is not None
    assert parent_in_list["habit_type"] == HabitType.COMPOSITE.value
    assert parent_in_list["parent_id"] is None

    children = [h for h in habits if h.get("parent_id") == parent_id]
    assert len(children) >= 1


def test_delete_composite_with_children() -> None:
    """Test deleting a composite habit when children exist."""
    # Create composite with child
    parent_resp = client.post(
        "/habits",
        json={
            "name": "To Delete",
            "description": "",
            "category": "Routine",
            "habit_type": HabitType.COMPOSITE.value,
            "target_value": None,
            "parent_id": None,
        },
    )
    parent_id = parent_resp.json()["id"]

    child_resp = client.post(
        f"/habits/{parent_id}/subhabits",
        json={
            "name": "Child",
            "description": "",
            "category": "Health",
            "habit_type": HabitType.BOOLEAN.value,
            "target_value": None,
            "parent_id": None,
        },
    )
    child_id = child_resp.json()["id"]

    # Delete parent
    delete_resp = client.delete(f"/habits/{parent_id}")
    assert delete_resp.status_code == 204

    # Parent should be gone
    get_parent = client.get(f"/habits/{parent_id}")
    assert get_parent.status_code == 404

    # Child still exists (orphaned)
    get_child = client.get(f"/habits/{child_id}")
    assert get_child.status_code == 200


def test_composite_with_no_children_stats() -> None:
    """Test getting stats for a composite with no children."""
    parent_resp = client.post(
        "/habits",
        json={
            "name": "Empty Routine",
            "description": "",
            "category": "Routine",
            "habit_type": HabitType.COMPOSITE.value,
            "target_value": None,
            "parent_id": None,
        },
    )
    parent_id = parent_resp.json()["id"]

    stats_resp = client.get(f"/habits/{parent_id}/stats")
    assert stats_resp.status_code == 200
    stats = stats_resp.json()

    assert stats["total"] == 0.0
    assert stats["current_streak"] == 0
    assert stats["average"] == 0.0

