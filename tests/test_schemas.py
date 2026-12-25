"""Unit tests for Pydantic validation schemas."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.schemas.assistant import AssistantChatRequest
from src.schemas.goal import GoalCreate, GoalStatus, GoalUpdate
from src.schemas.planner import DailyPlanRequest
from src.schemas.task import TaskCreate, TaskPriority, TaskStatus, TaskUpdate


def test_task_create_valid_and_trimmed() -> None:
    task = TaskCreate(
        title="  Write unit tests  ",
        description="  Cover schemas  ",
        priority="High",
        status="Pending",
        deadline="2026-12-30",
        estimated_duration_minutes=45,
    )
    assert task.title == "Write unit tests"
    assert task.description == "Cover schemas"
    assert task.priority == TaskPriority.HIGH
    assert task.status == TaskStatus.PENDING
    assert task.deadline == "2026-12-30"


def test_task_create_rejects_blank_title() -> None:
    with pytest.raises(ValidationError):
        TaskCreate(title="   ")


def test_task_create_rejects_invalid_priority_and_status() -> None:
    with pytest.raises(ValidationError):
        TaskCreate(title="Valid", priority="Urgent")  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        TaskCreate(title="Valid", status="Archived")  # type: ignore[arg-type]


def test_task_create_rejects_invalid_deadline_and_duration() -> None:
    with pytest.raises(ValidationError):
        TaskCreate(title="Valid", deadline="31-12-2026")
    with pytest.raises(ValidationError):
        TaskCreate(title="Valid", estimated_duration_minutes=0)
    with pytest.raises(ValidationError):
        TaskCreate(title="Valid", estimated_duration_minutes=2000)


def test_task_create_rejects_overlong_title() -> None:
    with pytest.raises(ValidationError):
        TaskCreate(title="x" * 151)


def test_task_update_partial_allows_optional_fields() -> None:
    upd = TaskUpdate(status=TaskStatus.COMPLETED, clear_deadline=True)
    assert upd.status == TaskStatus.COMPLETED
    assert upd.title is None
    assert upd.clear_deadline is True


def test_goal_progress_must_stay_between_0_and_100() -> None:
    assert GoalCreate(title="Read 12 books", progress=0).progress == 0
    assert GoalCreate(title="Read 12 books", progress=100).progress == 100
    with pytest.raises(ValidationError):
        GoalCreate(title="Invalid", progress=-1)
    with pytest.raises(ValidationError):
        GoalCreate(title="Invalid", progress=101)
    with pytest.raises(ValidationError):
        GoalUpdate(progress=150)


def test_goal_rejects_invalid_target_date_and_status() -> None:
    with pytest.raises(ValidationError):
        GoalCreate(title="Run marathon", target_date="not-a-date")
    with pytest.raises(ValidationError):
        GoalCreate(title="Run marathon", status="Paused")  # type: ignore[arg-type]
    g = GoalCreate(title="Run marathon", status=GoalStatus.ON_HOLD, target_date="2027-05-01")
    assert g.target_date == "2027-05-01"


def test_daily_plan_request_validation() -> None:
    req = DailyPlanRequest(plan_date="2026-12-25", start_time="9:05", available_hours=4.5, break_minutes=10)
    assert req.start_time == "09:05"
    assert req.available_minutes == 270

    with pytest.raises(ValidationError):
        DailyPlanRequest(plan_date="bad-date")
    with pytest.raises(ValidationError):
        DailyPlanRequest(plan_date="2026-12-25", start_time="25:00")
    with pytest.raises(ValidationError):
        DailyPlanRequest(plan_date="2026-12-25", available_hours=0)
    with pytest.raises(ValidationError):
        DailyPlanRequest(plan_date="2026-12-25", available_hours=20)


def test_assistant_chat_request_rejects_blank() -> None:
    with pytest.raises(ValidationError):
        AssistantChatRequest(message="   ")
    req = AssistantChatRequest(message="  What is overdue? ")
    assert req.message == "What is overdue?"
