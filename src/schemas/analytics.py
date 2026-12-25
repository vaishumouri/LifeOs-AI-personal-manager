"""Pydantic schemas for dashboard metrics, missed tasks, and analytics."""

from __future__ import annotations

from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from src.schemas.task import TaskPriority, TaskStatus


class DashboardMetrics(BaseModel):
    """Real-time KPI summary computed strictly from SQLite records."""

    total_tasks: int = 0
    completed_tasks: int = 0
    pending_tasks: int = 0
    in_progress_tasks: int = 0
    cancelled_tasks: int = 0
    overdue_tasks: int = 0
    active_goals: int = 0
    completed_goals: int = 0
    goal_completion_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    daily_productivity_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    completed_today: int = 0
    due_today_total: int = 0


class MissedTaskItem(BaseModel):
    """Structured report for a missed, overdue, or repeatedly rescheduled task."""

    task_id: int
    title: str
    priority: TaskPriority
    status: TaskStatus
    deadline: Optional[str] = None
    days_overdue: int = 0
    reschedule_count: int = 0
    missed_plan_count: int = 0
    categories: List[str] = Field(default_factory=list)
    recorded_reasons: List[str] = Field(default_factory=list)
    suggested_action: str
    suggested_reschedule_date: str


class AnalyticsSnapshot(BaseModel):
    """Aggregated analytics payload computed from SQLite."""

    completion_rate_pct: float = 0.0
    total_tasks: int = 0
    completed_tasks: int = 0
    pending_tasks: int = 0
    in_progress_tasks: int = 0
    cancelled_tasks: int = 0
    overdue_tasks: int = 0
    status_distribution: Dict[str, int] = Field(default_factory=dict)
    priority_distribution: Dict[str, int] = Field(default_factory=dict)
    daily_completion_trend: List[Dict[str, object]] = Field(default_factory=list)
    weekly_completion_trend: List[Dict[str, object]] = Field(default_factory=list)
    pending_trend: List[Dict[str, object]] = Field(default_factory=list)
    overdue_by_priority: Dict[str, int] = Field(default_factory=dict)
    goal_progress_list: List[Dict[str, object]] = Field(default_factory=list)
