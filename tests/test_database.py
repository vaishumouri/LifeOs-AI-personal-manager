"""Database initialization, constraints, foreign keys, and persistence tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.container import build_services
from src.database.connection import DatabaseManager
from src.database.init_db import initialize_database
from src.database.repositories import ActivityRepository, DailyPlanRepository, GoalRepository, TaskRepository
from src.exceptions import ConstraintViolationError


def test_initialize_database_creates_all_tables(tmp_path: Path) -> None:
    db_file = tmp_path / "lifeos_init.db"
    initialize_database(db_file)
    db = DatabaseManager(db_file)
    with db.connection() as conn:
        rows = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        tables = {r["name"] for r in rows}

    expected = {
        "goals",
        "tasks",
        "task_history",
        "daily_plans",
        "daily_plan_items",
        "activity_logs",
        "chat_sessions",
        "chat_messages",
    }
    assert expected.issubset(tables)


def test_reinitializing_database_preserves_existing_data(tmp_path: Path) -> None:
    db_file = tmp_path / "persist.db"
    initialize_database(db_file)
    db = DatabaseManager(db_file)
    goal_repo = GoalRepository(db)
    task_repo = TaskRepository(db)

    gid = goal_repo.create("Fitness", "Stay healthy", "2027-01-01", 20, "Active")
    tid = task_repo.create("Morning Run", "5km run", "High", "Pending", "2026-12-26", 30, gid)

    # Re-run initialization (simulating app restart)
    initialize_database(db_file)
    reopened_services = build_services(db_path=db_file)
    assert reopened_services.goals.get_goal(gid).title == "Fitness"
    assert reopened_services.tasks.get_task(tid).title == "Morning Run"


def test_foreign_key_enforcement_and_check_constraints(tmp_path: Path) -> None:
    db_file = tmp_path / "fk.db"
    initialize_database(db_file)
    db = DatabaseManager(db_file)
    task_repo = TaskRepository(db)
    goal_repo = GoalRepository(db)

    # Non-existent goal_id must fail foreign key check
    with pytest.raises(ConstraintViolationError):
        task_repo.create("Bad Link", "", "Medium", "Pending", None, 30, 9999)

    # Invalid goal progress must fail CHECK constraint
    with pytest.raises(ConstraintViolationError):
        goal_repo.create("Invalid Progress", "", None, 150, "Active")


def test_daily_plan_prevents_duplicate_task_entries(tmp_path: Path) -> None:
    db_file = tmp_path / "uniq_plan.db"
    initialize_database(db_file)
    db = DatabaseManager(db_file)
    task_repo = TaskRepository(db)
    plan_repo = DailyPlanRepository(db)

    tid = task_repo.create("Focus Task", "", "High", "Pending", "2026-12-25", 45, None)
    dup_items = [
        {
            "task_id": tid,
            "task_title": "Focus Task",
            "suggested_start": "09:00",
            "suggested_end": "09:45",
            "duration_minutes": 45,
            "priority": "High",
            "priority_score": 85.0,
            "reason": "test",
            "status": "Planned",
        },
        {
            "task_id": tid,
            "task_title": "Focus Task",
            "suggested_start": "10:00",
            "suggested_end": "10:45",
            "duration_minutes": 45,
            "priority": "High",
            "priority_score": 85.0,
            "reason": "duplicate",
            "status": "Planned",
        },
    ]
    with pytest.raises(ConstraintViolationError):
        plan_repo.save_plan("2026-12-25", "09:00", 120, 90, "dup", "", "deterministic", [], dup_items)


def test_activity_logging_and_goal_on_delete_set_null(tmp_path: Path) -> None:
    db_file = tmp_path / "activity.db"
    initialize_database(db_file)
    db = DatabaseManager(db_file)
    goal_repo = GoalRepository(db)
    task_repo = TaskRepository(db)
    act_repo = ActivityRepository(db)

    gid = goal_repo.create("Learn SQL", "", None, 10, "Active")
    tid = task_repo.create("Practice Joins", "", "Medium", "Pending", None, 30, gid)
    act_repo.log("task", tid, "task_created", "Created Practice Joins", {"priority": "Medium"})

    goal_repo.delete(gid)
    task = task_repo.get_by_id(tid)
    assert task is not None
    assert task["goal_id"] is None

    logs = act_repo.list_recent(limit=5)
    assert len(logs) == 1
    assert logs[0]["action"] == "task_created"
    assert logs[0]["metadata"]["priority"] == "Medium"
