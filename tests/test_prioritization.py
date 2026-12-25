"""Unit tests for deterministic Smart Task Prioritization."""

from __future__ import annotations

from datetime import date

from src.container import ServiceContainer
from src.schemas.goal import GoalCreate
from src.schemas.task import TaskCreate, TaskPriority, TaskStatus


def test_prioritization_is_deterministic_and_excludes_inactive(services: ServiceContainer) -> None:
    ref = date(2026, 12, 24)
    g = services.goals.create_goal(GoalCreate(title="Launch v1"))

    t_urgent = services.tasks.create_task(
        TaskCreate(
            title="Fix prod outage",
            priority=TaskPriority.HIGH,
            status=TaskStatus.IN_PROGRESS,
            deadline="2026-12-23",
            estimated_duration_minutes=15,
            goal_id=g.id,
        ),
        reference_date=ref,
    )
    t_normal = services.tasks.create_task(
        TaskCreate(
            title="Read article",
            priority=TaskPriority.LOW,
            status=TaskStatus.PENDING,
            deadline="2027-02-01",
            estimated_duration_minutes=180,
        ),
        reference_date=ref,
    )
    services.tasks.create_task(
        TaskCreate(title="Already done", priority=TaskPriority.HIGH, status=TaskStatus.COMPLETED),
        reference_date=ref,
    )
    services.tasks.create_task(
        TaskCreate(title="Cancelled", priority=TaskPriority.HIGH, status=TaskStatus.CANCELLED),
        reference_date=ref,
    )

    tasks = services.tasks.list_tasks(reference_date=ref)
    run1 = services.prioritization.prioritize_tasks(tasks, reference_date=ref)
    run2 = services.prioritization.prioritize_tasks(tasks, reference_date=ref)

    assert len(run1) == 2
    assert run1 == run2  # strictly deterministic
    assert run1[0].task_id == t_urgent.id
    assert run1[0].category == "Critical"
    assert run1[0].score == 100.0
    assert "overdue" in run1[0].reason
    assert run1[1].task_id == t_normal.id
    assert run1[1].category == "Low"
