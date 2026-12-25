"""Unit tests for TaskService and GoalService."""

from __future__ import annotations

from datetime import date

import pytest

from src.container import ServiceContainer
from src.exceptions import NotFoundError, ValidationError
from src.schemas.goal import GoalCreate, GoalStatus, GoalUpdate
from src.schemas.task import TaskCreate, TaskPriority, TaskStatus, TaskUpdate


def test_task_crud_search_filter_and_overdue(services: ServiceContainer) -> None:
    ref = date(2026, 12, 24)
    g = services.goals.create_goal(GoalCreate(title="Career Growth", progress=25))

    overdue_task = services.tasks.create_task(
        TaskCreate(
            title="Submit Expense Report",
            description="Q4 receipts",
            priority=TaskPriority.HIGH,
            deadline="2026-12-20",
            estimated_duration_minutes=30,
            goal_id=g.id,
        ),
        reference_date=ref,
    )
    done_past = services.tasks.create_task(
        TaskCreate(
            title="Old Completed Item",
            priority=TaskPriority.LOW,
            status=TaskStatus.COMPLETED,
            deadline="2026-12-01",
            estimated_duration_minutes=15,
        ),
        reference_date=ref,
    )
    cancelled_past = services.tasks.create_task(
        TaskCreate(
            title="Cancelled Item",
            priority=TaskPriority.MEDIUM,
            status=TaskStatus.CANCELLED,
            deadline="2026-12-05",
            estimated_duration_minutes=20,
        ),
        reference_date=ref,
    )

    assert overdue_task.is_overdue is True
    # Business rule #5: completed and cancelled tasks are never overdue
    assert done_past.is_overdue is False
    assert cancelled_past.is_overdue is False

    # Search & filter
    assert len(services.tasks.list_tasks(search="expense", reference_date=ref)) == 1
    assert len(services.tasks.list_tasks(overdue_only=True, reference_date=ref)) == 1
    assert len(services.tasks.list_tasks(goal_id=g.id, reference_date=ref)) == 1

    # Reschedule tracking
    updated = services.tasks.update_task(
        overdue_task.id,
        TaskUpdate(deadline="2026-12-26", change_reason="Waiting for invoice"),
        reference_date=ref,
    )
    assert updated.is_overdue is False
    assert updated.reschedule_count == 1

    # Complete task and clear deadline check
    done = services.tasks.update_task(
        overdue_task.id,
        TaskUpdate(status=TaskStatus.COMPLETED, clear_deadline=True),
        reference_date=ref,
    )
    assert done.status == TaskStatus.COMPLETED
    assert done.completed_at is not None
    assert done.deadline is None

    # Task history recorded
    hist = services.tasks.get_task_history(task_id=overdue_task.id)
    fields = {h["field_name"] for h in hist}
    assert {"created", "deadline", "status"}.issubset(fields)

    # Delete task
    services.tasks.delete_task(overdue_task.id)
    with pytest.raises(NotFoundError):
        services.tasks.get_task(overdue_task.id)


def test_task_rejects_missing_goal_id(services: ServiceContainer) -> None:
    with pytest.raises(ValidationError):
        services.tasks.create_task(TaskCreate(title="Orphan", goal_id=404))


def test_goal_crud_and_progress_completion_sync(services: ServiceContainer) -> None:
    g = services.goals.create_goal(GoalCreate(title="Launch Blog", description="Personal site", progress=40))
    assert g.status == GoalStatus.ACTIVE

    services.tasks.create_task(TaskCreate(title="Buy domain", status=TaskStatus.COMPLETED, goal_id=g.id))
    services.tasks.create_task(TaskCreate(title="Write intro", status=TaskStatus.PENDING, goal_id=g.id))

    fetched = services.goals.get_goal(g.id)
    assert fetched.linked_task_count == 2
    assert fetched.completed_task_count == 1

    # Setting progress to 100 auto-completes Active goal
    completed = services.goals.update_goal(g.id, GoalUpdate(progress=100))
    assert completed.status == GoalStatus.COMPLETED
    assert completed.progress == 100

    services.goals.delete_goal(g.id)
    with pytest.raises(NotFoundError):
        services.goals.get_goal(g.id)
