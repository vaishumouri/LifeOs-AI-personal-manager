"""Analytics calculations strictly derived from SQLite records (daily, weekly, monthly)."""

from __future__ import annotations

from collections import Counter
from datetime import date, timedelta
from typing import Any, Dict, List, Optional

from app.schemas.analytics import AnalyticsSnapshot
from app.schemas.task import TaskPriority, TaskStatus
from app.services.goal_service import GoalService
from app.services.task_service import TaskService


def _parse_date(val: Optional[str]) -> Optional[date]:
    if not val:
        return None
    try:
        return date.fromisoformat(str(val)[:10])
    except ValueError:
        return None


def _shift_month(year: int, month: int, delta: int) -> tuple[int, int]:
    total = (year * 12 + (month - 1)) + delta
    return total // 12, (total % 12) + 1


class AnalyticsService:
    def __init__(self, task_service: TaskService, goal_service: GoalService) -> None:
        self.task_service = task_service
        self.goal_service = goal_service

    def get_snapshot(
        self, days: int = 14, weeks: int = 6, months: int = 6, reference_date: Optional[date] = None
    ) -> AnalyticsSnapshot:
        today = reference_date or date.today()
        tasks = self.task_service.list_tasks(reference_date=today)
        goals = self.goal_service.list_goals()

        total = len(tasks)
        status_counts = Counter(t.status.value for t in tasks)
        prio_counts = Counter(t.priority.value for t in tasks)
        completed = status_counts.get(TaskStatus.COMPLETED.value, 0)
        pending = status_counts.get(TaskStatus.PENDING.value, 0)
        in_progress = status_counts.get(TaskStatus.IN_PROGRESS.value, 0)
        cancelled = status_counts.get(TaskStatus.CANCELLED.value, 0)
        overdue_list = [t for t in tasks if t.is_overdue]
        denom = total - cancelled
        rate = round((completed / denom) * 100.0, 1) if denom > 0 else 0.0

        status_dist = {s.value: status_counts.get(s.value, 0) for s in TaskStatus}
        prio_dist = {p.value: prio_counts.get(p.value, 0) for p in TaskPriority}
        overdue_by_prio = {p.value: sum(1 for t in overdue_list if t.priority == p) for p in TaskPriority}

        completed_dates = [_parse_date(t.completed_at) for t in tasks if t.status == TaskStatus.COMPLETED and t.completed_at]
        completed_by_day = Counter(d for d in completed_dates if d is not None)
        created_by_day = Counter(_parse_date(t.created_at) for t in tasks)

        daily: List[Dict[str, Any]] = []
        pending_trend: List[Dict[str, Any]] = []
        for offset in range(days - 1, -1, -1):
            d = today - timedelta(days=offset)
            open_cnt = 0
            for t in tasks:
                if t.status == TaskStatus.CANCELLED:
                    continue
                c_dt = _parse_date(t.created_at)
                if c_dt is not None and c_dt > d:
                    continue
                done_dt = _parse_date(t.completed_at)
                if t.status == TaskStatus.COMPLETED and done_dt is not None and done_dt <= d:
                    continue
                open_cnt += 1
            daily.append({"date": d.isoformat(), "label": d.strftime("%b %d"), "completed": completed_by_day.get(d, 0), "created": created_by_day.get(d, 0)})
            pending_trend.append({"date": d.isoformat(), "label": d.strftime("%b %d"), "open_tasks": open_cnt})

        cur_week = today - timedelta(days=today.weekday())
        weekly: List[Dict[str, Any]] = []
        for w_off in range(weeks - 1, -1, -1):
            w_start = cur_week - timedelta(days=7 * w_off)
            w_end = w_start + timedelta(days=6)
            weekly.append(
                {
                    "week": w_start.strftime("%b %d"),
                    "week_start": w_start.isoformat(),
                    "completed": sum(c for d, c in completed_by_day.items() if w_start <= d <= w_end),
                    "created": sum(c for d, c in created_by_day.items() if d is not None and w_start <= d <= w_end),
                }
            )

        monthly: List[Dict[str, Any]] = []
        for m_off in range(-(months - 1), 1):
            yy, mm = _shift_month(today.year, today.month, m_off)
            label = date(yy, mm, 1).strftime("%b %Y")
            monthly.append(
                {
                    "month": label,
                    "year_month": f"{yy:04d}-{mm:02d}",
                    "completed": sum(c for d, c in completed_by_day.items() if d.year == yy and d.month == mm),
                    "created": sum(c for d, c in created_by_day.items() if d is not None and d.year == yy and d.month == mm),
                }
            )

        goal_list = [
            {
                "id": g.id,
                "title": g.title,
                "progress": g.progress,
                "status": g.status.value,
                "target_date": g.target_date or "None",
                "linked_tasks": g.linked_task_count,
                "completed_tasks": g.completed_task_count,
            }
            for g in goals
        ]

        return AnalyticsSnapshot(
            completion_rate_pct=rate,
            total_tasks=total,
            completed_tasks=completed,
            pending_tasks=pending,
            in_progress_tasks=in_progress,
            cancelled_tasks=cancelled,
            overdue_tasks=len(overdue_list),
            status_distribution=status_dist,
            priority_distribution=prio_dist,
            daily_completion_trend=daily,
            weekly_completion_trend=weekly,
            monthly_completion_trend=monthly,
            pending_trend=pending_trend,
            overdue_by_priority=overdue_by_prio,
            goal_progress_list=goal_list,
        )
