"""Task management service with overdue detection and field-level change history."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional

from app.database.repositories import GoalRepository, TaskRepository, now_iso
from app.exceptions import NotFoundError, ValidationError
from app.schemas.task import TaskCreate, TaskResponse, TaskStatus, TaskUpdate
from app.services.activity_service import ActivityService


def is_task_overdue(
    deadline: Optional[str],
    status: str | TaskStatus,
    reference_date: Optional[date] = None,
) -> bool:
    status_val = status.value if isinstance(status, TaskStatus) else str(status)
    if status_val in (TaskStatus.COMPLETED.value, TaskStatus.CANCELLED.value):
        return False
    if not deadline:
        return False
    today = reference_date or date.today()
    try:
        due = date.fromisoformat(str(deadline)[:10])
    except ValueError:
        return False
    return due < today


class TaskService:
    def __init__(
        self,
        task_repo: TaskRepository,
        goal_repo: GoalRepository,
        activity_service: ActivityService,
    ) -> None:
        self.task_repo = task_repo
        self.goal_repo = goal_repo
        self.activity_service = activity_service

    def _to_response(self, row: Dict[str, Any], reference_date: Optional[date] = None) -> TaskResponse:
        enriched = dict(row)
        enriched["is_overdue"] = is_task_overdue(
            enriched.get("deadline"),
            enriched.get("status", "Pending"),
            reference_date=reference_date,
        )
        return TaskResponse.model_validate(enriched)

    def _ensure_goal_exists(self, goal_id: Optional[int]) -> None:
        if goal_id is not None and self.goal_repo.get_by_id(goal_id) is None:
            raise ValidationError(f"Selected goal (ID {goal_id}) does not exist.")

    def create_task(self, payload: TaskCreate, reference_date: Optional[date] = None) -> TaskResponse:
        self._ensure_goal_exists(payload.goal_id)
        task_id = self.task_repo.create(
            title=payload.title,
            description=payload.description,
            priority=payload.priority.value,
            status=payload.status.value,
            deadline=payload.deadline,
            estimated_duration_minutes=payload.estimated_duration_minutes,
            goal_id=payload.goal_id,
        )
        self.task_repo.add_history(task_id, payload.title, "created", None, payload.status.value, "Task created")
        self.activity_service.record(
            entity_type="task",
            entity_id=task_id,
            action="task_created",
            description=f"Created task '{payload.title}' [Priority: {payload.priority.value}, Due: {payload.deadline or 'none'}].",
            metadata={"title": payload.title, "priority": payload.priority.value, "deadline": payload.deadline},
        )
        return self.get_task(task_id, reference_date=reference_date)

    def get_task(self, task_id: int, reference_date: Optional[date] = None) -> TaskResponse:
        row = self.task_repo.get_by_id(task_id)
        if row is None:
            raise NotFoundError(f"Task with ID {task_id} was not found.")
        return self._to_response(row, reference_date=reference_date)

    def list_tasks(
        self,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        goal_id: Optional[int] = None,
        search: Optional[str] = None,
        overdue_only: bool = False,
        reference_date: Optional[date] = None,
    ) -> List[TaskResponse]:
        rows = self.task_repo.list_all(status=status, priority=priority, goal_id=goal_id, search=search)
        tasks = [self._to_response(r, reference_date=reference_date) for r in rows]
        if overdue_only:
            tasks = [t for t in tasks if t.is_overdue]
        return tasks

    def update_task(
        self,
        task_id: int,
        payload: TaskUpdate,
        reference_date: Optional[date] = None,
    ) -> TaskResponse:
        existing = self.get_task(task_id, reference_date=reference_date)
        changes: Dict[str, Any] = {}
        history_entries: List[tuple[str, Optional[str], Optional[str]]] = []

        if payload.title is not None and payload.title != existing.title:
            changes["title"] = payload.title
            history_entries.append(("title", existing.title, payload.title))
        if payload.description is not None and payload.description != existing.description:
            changes["description"] = payload.description
            history_entries.append(("description", existing.description[:80], payload.description[:80]))
        if payload.priority is not None and payload.priority != existing.priority:
            changes["priority"] = payload.priority.value
            history_entries.append(("priority", existing.priority.value, payload.priority.value))
        if payload.estimated_duration_minutes is not None and payload.estimated_duration_minutes != existing.estimated_duration_minutes:
            changes["estimated_duration_minutes"] = payload.estimated_duration_minutes
            history_entries.append(("estimated_duration_minutes", str(existing.estimated_duration_minutes), str(payload.estimated_duration_minutes)))

        if payload.clear_deadline and existing.deadline is not None:
            changes["deadline"] = None
            history_entries.append(("deadline", existing.deadline, None))
        elif payload.deadline is not None and payload.deadline != existing.deadline:
            changes["deadline"] = payload.deadline
            history_entries.append(("deadline", existing.deadline, payload.deadline))
            if existing.deadline is not None:
                changes["reschedule_count"] = existing.reschedule_count + 1

        if payload.clear_goal and existing.goal_id is not None:
            changes["goal_id"] = None
            history_entries.append(("goal_id", str(existing.goal_id), None))
        elif payload.goal_id is not None and payload.goal_id != existing.goal_id:
            self._ensure_goal_exists(payload.goal_id)
            changes["goal_id"] = payload.goal_id
            history_entries.append(("goal_id", str(existing.goal_id) if existing.goal_id else None, str(payload.goal_id)))

        became_completed = False
        if payload.status is not None and payload.status != existing.status:
            changes["status"] = payload.status.value
            history_entries.append(("status", existing.status.value, payload.status.value))
            if payload.status == TaskStatus.COMPLETED:
                changes["completed_at"] = now_iso()
                became_completed = True
            elif existing.status == TaskStatus.COMPLETED:
                changes["completed_at"] = None

        if changes:
            self.task_repo.update(task_id, changes)
            snap_title = str(changes.get("title", existing.title))
            for field_name, old_v, new_v in history_entries:
                self.task_repo.add_history(task_id, snap_title, field_name, old_v, new_v, payload.change_reason or "Updated via API")
            if became_completed:
                action, desc = "task_completed", f"Completed task '{snap_title}'."
            elif "deadline" in changes and existing.deadline is not None:
                action = "task_rescheduled"
                desc = f"Rescheduled task '{snap_title}' from {existing.deadline} to {changes.get('deadline') or 'none'}."
            else:
                action, desc = "task_updated", f"Updated task '{snap_title}'."
            self.activity_service.record("task", task_id, action, desc, {"changes": changes})

        return self.get_task(task_id, reference_date=reference_date)

    def delete_task(self, task_id: int) -> None:
        existing = self.get_task(task_id)
        self.task_repo.add_history(task_id, existing.title, "deleted", existing.status.value, None, "Task deleted by user")
        self.task_repo.delete(task_id)
        self.activity_service.record("task", task_id, "task_deleted", f"Deleted task '{existing.title}'.", {"title": existing.title})

    def get_task_history(self, task_id: Optional[int] = None, limit: int = 100) -> List[Dict[str, Any]]:
        return self.task_repo.list_history(task_id=task_id, limit=limit)
