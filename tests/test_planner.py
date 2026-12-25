"""Unit tests for the Daily Planner service."""

from __future__ import annotations

from datetime import date

from src.container import ServiceContainer
from src.schemas.planner import DailyPlanRequest
from src.schemas.task import TaskCreate, TaskPriority, TaskStatus


def test_planner_respects_available_hours_and_never_mutates_tasks(services: ServiceContainer) -> None:
    ref = date(2026, 12, 24)
    t1 = services.tasks.create_task(
        TaskCreate(
            title="High Urgent",
            priority=TaskPriority.HIGH,
            deadline="2026-12-24",
            estimated_duration_minutes=60,
        ),
        reference_date=ref,
    )
    t2 = services.tasks.create_task(
        TaskCreate(
            title="Medium Task",
            priority=TaskPriority.MEDIUM,
            deadline="2026-12-25",
            estimated_duration_minutes=50,
        ),
        reference_date=ref,
    )
    t3 = services.tasks.create_task(
        TaskCreate(
            title="Long Low Task",
            priority=TaskPriority.LOW,
            deadline="2027-01-15",
            estimated_duration_minutes=120,
        ),
        reference_date=ref,
    )

    req = DailyPlanRequest(
        plan_date="2026-12-24",
        start_time="09:00",
        available_hours=2.0,  # 120 minutes budget
        break_minutes=10,
        use_ai_enhancement=True,
    )
    plan = services.planner.generate_plan(
        req,
        ai_notes_provider=lambda payload: "Start with High Urgent before checking email.",
        save=True,
    )

    assert plan.id is not None
    assert plan.total_planned_minutes <= plan.available_minutes
    assert len(plan.items) == 2
    assert plan.items[0].task_id == t1.id
    assert plan.items[0].suggested_start == "09:00"
    assert plan.items[0].suggested_end == "10:00"
    assert plan.items[1].task_id == t2.id
    assert plan.items[1].suggested_start == "10:10"
    assert plan.items[1].suggested_end == "11:00"
    assert plan.total_planned_minutes == 120
    assert len(plan.unscheduled_tasks) == 1
    assert plan.unscheduled_tasks[0].task_id == t3.id
    assert plan.source == "ai_enhanced"
    assert "High Urgent" in plan.ai_notes

    # No duplicate tasks
    ids = [i.task_id for i in plan.items]
    assert len(ids) == len(set(ids))

    # Original tasks must NOT be automatically modified
    assert services.tasks.get_task(t1.id, reference_date=ref).status == TaskStatus.PENDING
    assert services.tasks.get_task(t3.id, reference_date=ref).deadline == "2027-01-15"
