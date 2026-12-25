"""Dashboard aggregation service returning full DashboardResponse DTO."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from app.schemas.analytics import DashboardMetrics, DashboardResponse
from app.schemas.goal import GoalStatus
from app.schemas.task import TaskStatus
from app.services.activity_service import ActivityService
from app.services.analytics_service import AnalyticsService
from app.services.goal_service import GoalService
from app.services.prioritization_service import PrioritizationService
from app.services.task_service import TaskService


class DashboardService:
    def __init__(
        self,
        task_service: TaskService,
        goal_service: GoalService,
        prioritization_service: PrioritizationService,
        analytics_service: AnalyticsService,
        activity_service: ActivityService,
    ) -> None:
        self.task_service = task_service
        self.goal_service = goal_service
        self.prioritization_service = prioritization_service
        self.analytics_service = analytics_service
        self.activity_service = activity_service

    def get_metrics(self, reference_date: Optional[date] = None) -> DashboardMetrics:
        today = reference_date or date.today()
        today_str = today.isoformat()
        tasks = self.task_service.list_tasks(reference_date=today)
        goals = self.goal_service.list_goals()

        total = len(tasks)
        completed = sum(1 for t in tasks if t.status == TaskStatus.COMPLETED)
        pending = sum(1 for t in tasks if t.status == TaskStatus.PENDING)
        in_progress = sum(1 for t in tasks if t.status == TaskStatus.IN_PROGRESS)
        cancelled = sum(1 for t in tasks if t.status == TaskStatus.CANCELLED)
        overdue = sum(1 for t in tasks if t.is_overdue)

        active_goals = sum(1 for g in goals if g.status == GoalStatus.ACTIVE)
        completed_goals = sum(1 for g in goals if g.status == GoalStatus.COMPLETED)
        rel_goals = [g for g in goals if g.status != GoalStatus.CANCELLED]
        goal_pct = round(sum(g.progress for g in rel_goals) / len(rel_goals), 1) if rel_goals else 0.0

        due_today_active = [t for t in tasks if t.deadline == today_str and t.status in (TaskStatus.PENDING, TaskStatus.IN_PROGRESS)]
        completed_today = [t for t in tasks if t.status == TaskStatus.COMPLETED and t.completed_at and t.completed_at[:10] == today_str]
        due_total = len(due_today_active) + len(completed_today)
        denom = total - cancelled
        comp_rate = round((completed / denom) * 100.0, 1) if denom > 0 else 0.0
        daily_pct = round((len(completed_today) / due_total) * 100.0, 1) if due_total > 0 else comp_rate

        return DashboardMetrics(
            total_tasks=total,
            completed_tasks=completed,
            pending_tasks=pending,
            in_progress_tasks=in_progress,
            cancelled_tasks=cancelled,
            overdue_tasks=overdue,
            active_goals=active_goals,
            completed_goals=completed_goals,
            goal_completion_pct=goal_pct,
            daily_productivity_pct=daily_pct,
            completion_rate_pct=comp_rate,
            completed_today=len(completed_today),
            due_today_total=due_total,
        )

    def get_summary(self, reference_date: Optional[date] = None) -> DashboardResponse:
        today = reference_date or date.today()
        today_str = today.isoformat()
        week_str = (today + timedelta(days=7)).isoformat()
        tasks = self.task_service.list_tasks(reference_date=today)
        metrics = self.get_metrics(reference_date=today)
        snap = self.analytics_service.get_snapshot(days=7, weeks=6, reference_date=today)

        todays_tasks = [t for t in tasks if t.status in (TaskStatus.PENDING, TaskStatus.IN_PROGRESS) and (t.deadline == today_str or t.status == TaskStatus.IN_PROGRESS)]
        upcoming = sorted(
            [t for t in tasks if t.status in (TaskStatus.PENDING, TaskStatus.IN_PROGRESS) and t.deadline and today_str < t.deadline <= week_str],
            key=lambda x: x.deadline or "",
        )
        overdue_alerts = sorted([t for t in tasks if t.is_overdue], key=lambda x: x.deadline or "")
        top_prio = self.prioritization_service.prioritize_tasks(tasks, reference_date=today)[:5]
        recent = self.activity_service.get_recent(limit=8)

        return DashboardResponse(
            metrics=metrics,
            todays_tasks=todays_tasks,
            upcoming_deadlines=upcoming,
            overdue_alerts=overdue_alerts,
            top_priorities=top_prio,
            recent_activity=recent,
            weekly_productivity=snap.weekly_completion_trend,
            status_distribution=snap.status_distribution,
            priority_distribution=snap.priority_distribution,
        )
