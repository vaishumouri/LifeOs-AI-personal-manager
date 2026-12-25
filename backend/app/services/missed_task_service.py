"""Missed, overdue, and repeatedly rescheduled task detection service."""

from __future__ import annotations

from collections import Counter
from datetime import date, timedelta
from typing import List, Optional

from app.database.repositories import DailyPlanRepository
from app.schemas.analytics import MissedTaskItem
from app.schemas.task import TaskPriority, TaskStatus
from app.services.task_service import TaskService


class MissedTaskService:
    def __init__(self, task_service: TaskService, plan_repo: DailyPlanRepository, reschedule_threshold: int = 2) -> None:
        self.task_service = task_service
        self.plan_repo = plan_repo
        self.reschedule_threshold = max(1, reschedule_threshold)

    def detect_missed_tasks(self, reference_date: Optional[date] = None) -> List[MissedTaskItem]:
        today = reference_date or date.today()
        tasks = self.task_service.list_tasks(reference_date=today)
        missed_rows = self.plan_repo.list_missed_plan_items(before_date=today.isoformat())
        plan_counts = Counter(int(r["task_id"]) for r in missed_rows if r.get("task_id") is not None)
        plan_dates: dict[int, List[str]] = {}
        for r in missed_rows:
            tid = r.get("task_id")
            if tid is not None:
                plan_dates.setdefault(int(tid), []).append(str(r.get("plan_date", "")))

        out: List[MissedTaskItem] = []
        for t in tasks:
            if t.status in (TaskStatus.COMPLETED, TaskStatus.CANCELLED):
                continue
            categories: List[str] = []
            reasons: List[str] = []
            days_overdue = 0

            if t.is_overdue and t.deadline:
                days_overdue = (today - date.fromisoformat(t.deadline[:10])).days
                categories.append("Overdue Deadline")
                reasons.append(f"Deadline was {t.deadline} ({days_overdue} day{'s' if days_overdue != 1 else ''} ago); status is '{t.status.value}'.")

            pm = plan_counts.get(t.id, 0)
            if pm > 0:
                categories.append("Missed Planned Activity")
                sample = ", ".join(sorted(set(plan_dates.get(t.id, [])))[:3])
                reasons.append(f"Missed in {pm} past daily plan(s) ({sample}).")

            if t.reschedule_count >= self.reschedule_threshold:
                categories.append("Repeatedly Rescheduled")
                reasons.append(f"Deadline rescheduled {t.reschedule_count} time(s) in recorded history.")

            if not categories:
                continue

            if t.priority == TaskPriority.HIGH and days_overdue > 0:
                action, next_date = "Complete first today or break into smaller subtasks.", today.isoformat()
            elif t.reschedule_count >= self.reschedule_threshold:
                action, next_date = "Re-evaluate scope/duration or schedule a dedicated focus block.", (today + timedelta(days=1)).isoformat()
            elif days_overdue > 0:
                action, next_date = "Schedule into today's plan to regain momentum.", today.isoformat()
            else:
                action, next_date = "Add to tomorrow's daily plan.", (today + timedelta(days=1)).isoformat()

            out.append(
                MissedTaskItem(
                    task_id=t.id,
                    title=t.title,
                    priority=t.priority,
                    status=t.status,
                    deadline=t.deadline,
                    days_overdue=days_overdue,
                    reschedule_count=t.reschedule_count,
                    missed_plan_count=pm,
                    categories=categories,
                    recorded_reasons=reasons,
                    suggested_action=action,
                    suggested_reschedule_date=next_date,
                )
            )

        out.sort(key=lambda x: (-x.days_overdue, -x.missed_plan_count, -x.reschedule_count, x.task_id))
        return out
