"""Dashboard aggregation service pulling live KPIs and views from SQLite."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Dict, List, Optional

from src.schemas.analytics import DashboardMetrics
from src.schemas.goal import GoalStatus
from src.schemas.task import TaskResponse, TaskStatus
from src.services.activity_service import ActivityService
from src.services.analytics_service import AnalyticsService
from src.services.goal_service import GoalService
from src.services.prioritization_service import PrioritizationService
from src.services.task_service import TaskService


class DashboardService:
    """Computes real-time dashboard metrics and widgets from SQLite services."""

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
        relevant_goals = [g for g in goals if g.status != GoalStatus.CANCELLED]
        goal_completion_pct = (
            round(sum(g.progress for g in relevant_goals) / len(relevant_goals), 1)
            if relevant_goals
            else 0.0
        )

        # Daily productivity: tasks completed today relative to tasks due today + completed today
        due_today_active = [
            t
            for t in tasks
            if t.deadline == today_str and t.status in (TaskStatus.PENDING, TaskStatus.IN_PROGRESS)
        ]
        completed_today = [
            t
            for t in tasks
            if t.status == TaskStatus.COMPLETED and t.completed_at and t.completed_at[:10] == today_str
        ]
        due_today_total = len(due_today_active) + len(completed_today)
        if due_today_total > 0:
            daily_pct = round((len(completed_today) / due_today_total) * 100.0, 1)
        elif total - cancelled > 0:
            daily_pct = round((completed / (total - cancelled)) * 100.0, 1)
        else:
            daily_pct = 0.0

        return DashboardMetrics(
            total_tasks=total,
            completed_tasks=completed,
            pending_tasks=pending,
            in_progress_tasks=in_progress,
            cancelled_tasks=cancelled,
            overdue_tasks=overdue,
            active_goals=active_goals,
            completed_goals=completed_goals,
            goal_completion_pct=goal_completion_pct,
            daily_productivity_pct=daily_pct,
            completed_today=len(completed_today),
            due_today_total=due_today_total,
        )

    def get_dashboard_data(self, reference_date: Optional[date] = None) -> Dict[str, Any]:
        today = reference_date or date.today()
        today_str = today.isoformat()
        week_ahead_str = (today + timedelta(days=7)).isoformat()

        tasks = self.task_service.list_tasks(reference_date=today)
        metrics = self.get_metrics(reference_date=today)
        analytics = self.analytics_service.get_snapshot(days=7, weeks=4, reference_date=today)

        todays_tasks: List[TaskResponse] = [
            t
            for t in tasks
            if t.status in (TaskStatus.PENDING, TaskStatus.IN_PROGRESS)
            and (t.deadline == today_str or t.status == TaskStatus.IN_PROGRESS)
        ]
        upcoming_deadlines: List[TaskResponse] = sorted(
            [
                t
                for t in tasks
                if t.status in (TaskStatus.PENDING, TaskStatus.IN_PROGRESS)
                and t.deadline is not None
                and today_str < t.deadline <= week_ahead_str
            ],
            key=lambda x: x.deadline or "",
        )
        overdue_alerts: List[TaskResponse] = sorted(
            [t for t in tasks if t.is_overdue],
            key=lambda x: x.deadline or "",
        )
        top_priorities = self.prioritization_service.prioritize_tasks(tasks, reference_date=today)[:5]
        recent_activity = self.activity_service.get_recent(limit=8)

        return {
            "metrics": metrics,
            "todays_tasks": todays_tasks,
            "upcoming_deadlines": upcoming_deadlines,
            "overdue_alerts": overdue_alerts,
            "top_priorities": top_priorities,
            "recent_activity": recent_activity,
            "analytics": analytics,
        }
