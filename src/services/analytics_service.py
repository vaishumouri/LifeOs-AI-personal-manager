"""Analytics calculations strictly derived from SQLite database records."""

from __future__ import annotations

from collections import Counter
from datetime import date, timedelta
from typing import Dict, List, Optional

from src.schemas.analytics import AnalyticsSnapshot
from src.schemas.task import TaskPriority, TaskStatus
from src.services.goal_service import GoalService
from src.services.task_service import TaskService


def _extract_date(iso_text: Optional[str]) -> Optional[date]:
    if not iso_text:
        return None
    try:
        return date.fromisoformat(str(iso_text)[:10])
    except ValueError:
        return None


class AnalyticsService:
    """Computes daily/weekly productivity trends and distributions from live data."""

    def __init__(self, task_service: TaskService, goal_service: GoalService) -> None:
        self.task_service = task_service
        self.goal_service = goal_service

    def get_snapshot(
        self,
        days: int = 14,
        weeks: int = 6,
        reference_date: Optional[date] = None,
    ) -> AnalyticsSnapshot:
        today = reference_date or date.today()
        tasks = self.task_service.list_tasks(reference_date=today)
        goals = self.goal_service.list_goals()

        total = len(tasks)
        status_counts = Counter(t.status.value for t in tasks)
        priority_counts = Counter(t.priority.value for t in tasks)

        completed = status_counts.get(TaskStatus.COMPLETED.value, 0)
        pending = status_counts.get(TaskStatus.PENDING.value, 0)
        in_progress = status_counts.get(TaskStatus.IN_PROGRESS.value, 0)
        cancelled = status_counts.get(TaskStatus.CANCELLED.value, 0)
        overdue_list = [t for t in tasks if t.is_overdue]
        overdue = len(overdue_list)

        denominator = total - cancelled
        completion_rate = round((completed / denominator) * 100.0, 1) if denominator > 0 else 0.0

        # Canonical dictionaries including zero counts so charts stay consistent
        status_dist: Dict[str, int] = {s.value: status_counts.get(s.value, 0) for s in TaskStatus}
        priority_dist: Dict[str, int] = {p.value: priority_counts.get(p.value, 0) for p in TaskPriority}
        overdue_by_priority: Dict[str, int] = {
            p.value: sum(1 for t in overdue_list if t.priority == p) for p in TaskPriority
        }

        # Daily completion trend & pending backlog trend over last `days` days
        completion_dates = [
            _extract_date(t.completed_at) for t in tasks if t.status == TaskStatus.COMPLETED and t.completed_at
        ]
        completed_by_day = Counter(d for d in completion_dates if d is not None)
        created_by_day = Counter(_extract_date(t.created_at) for t in tasks)

        daily_trend: List[Dict[str, object]] = []
        pending_trend: List[Dict[str, object]] = []
        for offset in range(days - 1, -1, -1):
            day = today - timedelta(days=offset)
            # Tasks created on or before `day`, not cancelled, and not completed on or before `day`
            open_as_of_day = 0
            for t in tasks:
                if t.status == TaskStatus.CANCELLED:
                    continue
                c_date = _extract_date(t.created_at)
                if c_date is not None and c_date > day:
                    continue
                done_date = _extract_date(t.completed_at)
                if t.status == TaskStatus.COMPLETED and done_date is not None and done_date <= day:
                    continue
                open_as_of_day += 1

            daily_trend.append(
                {
                    "date": day.isoformat(),
                    "completed": completed_by_day.get(day, 0),
                    "created": created_by_day.get(day, 0),
                }
            )
            pending_trend.append(
                {
                    "date": day.isoformat(),
                    "open_tasks": open_as_of_day,
                }
            )

        # Weekly completion trend (ISO Monday-Sunday buckets)
        current_week_start = today - timedelta(days=today.weekday())
        weekly_trend: List[Dict[str, object]] = []
        for w_offset in range(weeks - 1, -1, -1):
            w_start = current_week_start - timedelta(days=7 * w_offset)
            w_end = w_start + timedelta(days=6)
            w_completed = sum(
                cnt for d, cnt in completed_by_day.items() if w_start <= d <= w_end
            )
            w_created = sum(
                cnt for d, cnt in created_by_day.items() if d is not None and w_start <= d <= w_end
            )
            weekly_trend.append(
                {
                    "week": f"{w_start.strftime('%b %d')}",
                    "week_start": w_start.isoformat(),
                    "completed": w_completed,
                    "created": w_created,
                }
            )

        goal_progress_list = [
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
            completion_rate_pct=completion_rate,
            total_tasks=total,
            completed_tasks=completed,
            pending_tasks=pending,
            in_progress_tasks=in_progress,
            cancelled_tasks=cancelled,
            overdue_tasks=overdue,
            status_distribution=status_dist,
            priority_distribution=priority_dist,
            daily_completion_trend=daily_trend,
            weekly_completion_trend=weekly_trend,
            pending_trend=pending_trend,
            overdue_by_priority=overdue_by_priority,
            goal_progress_list=goal_progress_list,
        )
