"""Unit tests for Missed Task Detection."""

from __future__ import annotations

from datetime import date

from src.container import ServiceContainer
from src.schemas.planner import DailyPlanRequest
from src.schemas.task import TaskCreate, TaskPriority, TaskStatus, TaskUpdate


def test_missed_task_detection_identifies_overdue_missed_plan_and_reschedules(
    services: ServiceContainer,
) -> None:
    today = date(2026, 12, 24)
    overdue = services.tasks.create_task(
        TaskCreate(
            title="File taxes",
            priority=TaskPriority.HIGH,
            deadline="2026-12-20",
            estimated_duration_minutes=45,
        ),
        reference_date=today,
    )
    # Create a past plan containing `overdue`
    services.planner.generate_plan(
        DailyPlanRequest(plan_date="2026-12-21", start_time="09:00", available_hours=4.0),
        save=True,
    )

    rescheduled = services.tasks.create_task(
        TaskCreate(
            title="Clean garage",
            priority=TaskPriority.LOW,
            deadline="2026-12-26",
            estimated_duration_minutes=60,
        ),
        reference_date=today,
    )
    services.tasks.update_task(rescheduled.id, TaskUpdate(deadline="2026-12-28"), reference_date=today)
    services.tasks.update_task(rescheduled.id, TaskUpdate(deadline="2026-12-30"), reference_date=today)

    # Completed overdue task must NOT appear
    services.tasks.create_task(
        TaskCreate(
            title="Done old task",
            status=TaskStatus.COMPLETED,
            deadline="2026-12-10",
            estimated_duration_minutes=15,
        ),
        reference_date=today,
    )

    missed = services.missed_tasks.detect_missed_tasks(reference_date=today)
    by_id = {m.task_id: m for m in missed}

    assert set(by_id.keys()) == {overdue.id, rescheduled.id}
    assert "Overdue Deadline" in by_id[overdue.id].categories
    assert "Missed Planned Activity" in by_id[overdue.id].categories
    assert by_id[overdue.id].days_overdue == 4
    assert "Repeatedly Rescheduled" in by_id[rescheduled.id].categories
    assert by_id[rescheduled.id].reschedule_count == 2
