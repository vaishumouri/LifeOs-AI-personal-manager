"""Transparent, deterministic smart task prioritization engine."""

from __future__ import annotations

from datetime import date
from typing import List, Optional, Tuple

from src.schemas.task import PrioritizedTask, TaskPriority, TaskResponse, TaskStatus

_PRIORITY_POINTS = {
    TaskPriority.HIGH: 35.0,
    TaskPriority.MEDIUM: 22.0,
    TaskPriority.LOW: 10.0,
}


def _deadline_points(deadline: Optional[str], today: date) -> Tuple[float, str]:
    if not deadline:
        return 6.0, "no deadline set"
    try:
        due = date.fromisoformat(deadline[:10])
    except ValueError:
        return 6.0, "unparsed deadline"

    days_left = (due - today).days
    if days_left < 0:
        days_late = abs(days_left)
        return 40.0, f"overdue by {days_late} day{'s' if days_late != 1 else ''}"
    if days_left == 0:
        return 36.0, "due today"
    if days_left == 1:
        return 30.0, "due tomorrow"
    if days_left <= 3:
        return 24.0, f"due in {days_left} days"
    if days_left <= 7:
        return 16.0, f"due in {days_left} days"
    if days_left <= 14:
        return 10.0, f"due in {days_left} days"
    return 5.0, f"due in {days_left} days"


def _duration_points(minutes: int) -> Tuple[float, str]:
    if minutes <= 15:
        return 10.0, "quick win (<=15m)"
    if minutes <= 30:
        return 8.0, "short task (<=30m)"
    if minutes <= 60:
        return 6.0, "focused block (<=1h)"
    if minutes <= 120:
        return 4.0, "deep work (<=2h)"
    return 2.0, "long task (>2h)"


def _score_category(score: float) -> str:
    if score >= 75.0:
        return "Critical"
    if score >= 55.0:
        return "High"
    if score >= 35.0:
        return "Medium"
    return "Low"


class PrioritizationService:
    """Deterministic Python scoring engine for ranking active tasks."""

    def score_task(
        self,
        task: TaskResponse,
        reference_date: Optional[date] = None,
    ) -> Optional[PrioritizedTask]:
        """Compute priority score for an active task.

        Completed and Cancelled tasks are excluded and return None.
        """
        if task.status in (TaskStatus.COMPLETED, TaskStatus.CANCELLED):
            return None

        today = reference_date or date.today()
        p_pts = _PRIORITY_POINTS[task.priority]
        d_pts, d_reason = _deadline_points(task.deadline, today)
        s_pts = 10.0 if task.status == TaskStatus.IN_PROGRESS else 4.0
        g_pts = 5.0 if task.goal_id is not None else 0.0
        t_pts, t_reason = _duration_points(task.estimated_duration_minutes)

        total = round(min(100.0, p_pts + d_pts + s_pts + g_pts + t_pts), 1)
        category = _score_category(total)

        reasons = [f"{task.priority.value} priority (+{int(p_pts)})", f"{d_reason} (+{int(d_pts)})"]
        if task.status == TaskStatus.IN_PROGRESS:
            reasons.append("already in progress (+10)")
        if task.goal_id is not None:
            goal_label = f"goal '{task.goal_title}'" if task.goal_title else f"goal #{task.goal_id}"
            reasons.append(f"linked to {goal_label} (+5)")
        reasons.append(f"{t_reason} (+{int(t_pts)})")

        return PrioritizedTask(
            task_id=task.id,
            title=task.title,
            priority=task.priority,
            status=task.status,
            deadline=task.deadline,
            estimated_duration_minutes=task.estimated_duration_minutes,
            goal_id=task.goal_id,
            goal_title=task.goal_title,
            is_overdue=task.is_overdue,
            score=total,
            category=category,
            reason="; ".join(reasons),
        )

    def prioritize_tasks(
        self,
        tasks: List[TaskResponse],
        reference_date: Optional[date] = None,
    ) -> List[PrioritizedTask]:
        """Score and rank active tasks consistently (highest score first)."""
        today = reference_date or date.today()
        scored: List[PrioritizedTask] = []
        for task in tasks:
            item = self.score_task(task, reference_date=today)
            if item is not None:
                scored.append(item)

        scored.sort(
            key=lambda x: (
                -x.score,
                x.deadline or "9999-12-31",
                x.estimated_duration_minutes,
                x.task_id,
            )
        )
        return scored
