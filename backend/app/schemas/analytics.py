"""Pydantic schemas for dashboard summary, missed tasks, and analytics."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.schemas.task import PrioritizedTask, TaskPriority, TaskResponse, TaskStatus


class DashboardMetrics(BaseModel):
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
    completion_rate_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    completed_today: int = 0
    due_today_total: int = 0


class MissedTaskItem(BaseModel):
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
    completion_rate_pct: float = 0.0
    total_tasks: int = 0
    completed_tasks: int = 0
    pending_tasks: int = 0
    in_progress_tasks: int = 0
    cancelled_tasks: int = 0
    overdue_tasks: int = 0
    status_distribution: Dict[str, int] = Field(default_factory=dict)
    priority_distribution: Dict[str, int] = Field(default_factory=dict)
    daily_completion_trend: List[Dict[str, Any]] = Field(default_factory=list)
    weekly_completion_trend: List[Dict[str, Any]] = Field(default_factory=list)
    monthly_completion_trend: List[Dict[str, Any]] = Field(default_factory=list)
    pending_trend: List[Dict[str, Any]] = Field(default_factory=list)
    overdue_by_priority: Dict[str, int] = Field(default_factory=dict)
    goal_progress_list: List[Dict[str, Any]] = Field(default_factory=list)


class DashboardResponse(BaseModel):
    metrics: DashboardMetrics
    todays_tasks: List[TaskResponse] = Field(default_factory=list)
    upcoming_deadlines: List[TaskResponse] = Field(default_factory=list)
    overdue_alerts: List[TaskResponse] = Field(default_factory=list)
    top_priorities: List[PrioritizedTask] = Field(default_factory=list)
    recent_activity: List[Dict[str, Any]] = Field(default_factory=list)
    weekly_productivity: List[Dict[str, Any]] = Field(default_factory=list)
    status_distribution: Dict[str, int] = Field(default_factory=dict)
    priority_distribution: Dict[str, int] = Field(default_factory=dict)
