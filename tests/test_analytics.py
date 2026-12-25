"""Unit tests for AnalyticsService calculations."""

from __future__ import annotations

from datetime import date

from src.container import ServiceContainer
from src.schemas.goal import GoalCreate
from src.schemas.task import TaskCreate, TaskPriority, TaskStatus


def test_analytics_computes_accurate_rates_and_distributions(services: ServiceContainer) -> None:
    today = date.today()
    services.goals.create_goal(GoalCreate(title="Health", progress=60))
    services.tasks.create_task(TaskCreate(title="T1", priority=TaskPriority.HIGH, status=TaskStatus.COMPLETED))
    services.tasks.create_task(TaskCreate(title="T2", priority=TaskPriority.HIGH, status=TaskStatus.PENDING, deadline="2020-01-01"))
    services.tasks.create_task(TaskCreate(title="T3", priority=TaskPriority.MEDIUM, status=TaskStatus.IN_PROGRESS))
    services.tasks.create_task(TaskCreate(title="T4", priority=TaskPriority.LOW, status=TaskStatus.CANCELLED))

    snap = services.analytics.get_snapshot(days=7, weeks=4, reference_date=today)
    assert snap.total_tasks == 4
    assert snap.completed_tasks == 1
    assert snap.pending_tasks == 1
    assert snap.in_progress_tasks == 1
    assert snap.cancelled_tasks == 1
    assert snap.overdue_tasks == 1
    # 1 completed / (4 total - 1 cancelled) = 33.3%
    assert snap.completion_rate_pct == 33.3
    assert snap.priority_distribution == {"Low": 1, "Medium": 1, "High": 2}
    assert snap.overdue_by_priority == {"Low": 0, "Medium": 0, "High": 1}
    assert len(snap.daily_completion_trend) == 7
    assert len(snap.weekly_completion_trend) == 4
    assert len(snap.goal_progress_list) == 1
    assert snap.goal_progress_list[0]["progress"] == 60
