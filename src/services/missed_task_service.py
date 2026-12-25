"""Missed and overdue task detection service using strictly recorded facts."""

from __future__ import annotations

from collections import Counter
from datetime import date, timedelta
from typing import List, Optional

from src.database.repositories import DailyPlanRepository
from src.schemas.analytics import MissedTaskItem
from src.schemas.task import TaskPriority, TaskStatus
from src.services.task_service import TaskService


class MissedTaskService:
    """Detects overdue, missed planned, and repeatedly rescheduled tasks.

    Never fabricates causes — every listed reason comes strictly from SQLite records.
    """

    def __init__(
        self,
        task_service: TaskService,
        plan_repo: DailyPlanRepository,
        reschedule_threshold: int = 2,
    ) -> None:
        self.task_service = task_service
        self.plan_repo = plan_repo
        self.reschedule_threshold = max(1, reschedule_threshold)

    def detect_missed_tasks(self, reference_date: Optional[date] = None) -> List[MissedTaskItem]:
        today = reference_date or date.today()
        tasks = self.task_service.list_tasks(reference_date=today)

        missed_plan_rows = self.plan_repo.list_missed_plan_items(before_date=today.isoformat())
        missed_plan_counts = Counter(
            int(row["task_id"]) for row in missed_plan_rows if row.get("task_id") is not None
        )
        missed_plan_dates: dict[int, List[str]] = {}
        for row in missed_plan_rows:
            tid = row.get("task_id")
            if tid is not None:
                missed_plan_dates.setdefault(int(tid), []).append(str(row.get("plan_date", "")))

        results: List[MissedTaskItem] = []
        for task in tasks:
            if task.status in (TaskStatus.COMPLETED, TaskStatus.CANCELLED):
                continue

            categories: List[str] = []
            reasons: List[str] = []
            days_overdue = 0

            if task.is_overdue and task.deadline:
                due = date.fromisoformat(task.deadline[:10])
                days_overdue = (today - due).days
                categories.append("Overdue Deadline")
                reasons.append(
                    f"Deadline was {task.deadline} ({days_overdue} day{'s' if days_overdue != 1 else ''} ago) "
                    f"and recorded status is '{task.status.value}'."
                )

            plan_miss_count = missed_plan_counts.get(task.id, 0)
            if plan_miss_count > 0:
                categories.append("Missed Planned Activity")
                sample_dates = ", ".join(sorted(set(missed_plan_dates.get(task.id, [])))[:3])
                reasons.append(
                    f"Appeared in {plan_miss_count} past daily plan(s) ({sample_dates}) without being completed."
                )

            if task.reschedule_count >= self.reschedule_threshold:
                categories.append("Repeatedly Rescheduled")
                reasons.append(
                    f"Deadline has been changed/rescheduled {task.reschedule_count} time(s) in task history."
                )

            if not categories:
                continue

            # Deterministic, transparent suggested next action
            if task.priority == TaskPriority.HIGH and days_overdue > 0:
                suggested_action = "Complete first today or split into smaller subtasks if blocked."
                suggested_date = today.isoformat()
            elif task.reschedule_count >= self.reschedule_threshold:
                suggested_action = (
                    "Review scope or estimated duration; schedule a dedicated focus block or cancel if no longer relevant."
                )
                suggested_date = (today + timedelta(days=1)).isoformat()
            elif days_overdue > 3:
                suggested_action = "Re-evaluate urgency: reschedule to tomorrow or move to Completed/Cancelled."
                suggested_date = (today + timedelta(days=1)).isoformat()
            elif days_overdue > 0:
                suggested_action = "Schedule into today's daily plan to recover momentum."
                suggested_date = today.isoformat()
            else:
                suggested_action = "Add to the next daily plan and reserve dedicated time."
                suggested_date = (today + timedelta(days=1)).isoformat()

            results.append(
                MissedTaskItem(
                    task_id=task.id,
                    title=task.title,
                    priority=task.priority,
                    status=task.status,
                    deadline=task.deadline,
                    days_overdue=days_overdue,
                    reschedule_count=task.reschedule_count,
                    missed_plan_count=plan_miss_count,
                    categories=categories,
                    recorded_reasons=reasons,
                    suggested_action=suggested_action,
                    suggested_reschedule_date=suggested_date,
                )
            )

        results.sort(
            key=lambda x: (
                -x.days_overdue,
                -x.missed_plan_count,
                -x.reschedule_count,
                0 if x.priority == TaskPriority.HIGH else (1 if x.priority == TaskPriority.MEDIUM else 2),
                x.task_id,
            )
        )
        return results
