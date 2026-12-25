"""Personal goal management service."""

from __future__ import annotations

from typing import List, Optional

from src.database.repositories import GoalRepository
from src.exceptions import NotFoundError
from src.schemas.goal import GoalCreate, GoalResponse, GoalStatus, GoalUpdate
from src.services.activity_service import ActivityService


class GoalService:
    """CRUD and progress tracking service for personal goals."""

    def __init__(self, goal_repo: GoalRepository, activity_service: ActivityService) -> None:
        self.goal_repo = goal_repo
        self.activity_service = activity_service

    def create_goal(self, payload: GoalCreate) -> GoalResponse:
        status = payload.status
        progress = payload.progress
        if status == GoalStatus.COMPLETED and progress < 100:
            progress = 100
        elif progress == 100 and status == GoalStatus.ACTIVE:
            status = GoalStatus.COMPLETED

        goal_id = self.goal_repo.create(
            title=payload.title,
            description=payload.description,
            target_date=payload.target_date,
            progress=progress,
            status=status.value,
        )
        self.activity_service.record(
            entity_type="goal",
            entity_id=goal_id,
            action="goal_created",
            description=f"Created goal '{payload.title}' (target: {payload.target_date or 'none'}, progress: {progress}%).",
            metadata={"title": payload.title, "progress": progress, "status": status.value},
        )
        return self.get_goal(goal_id)

    def get_goal(self, goal_id: int) -> GoalResponse:
        row = self.goal_repo.get_by_id(goal_id)
        if row is None:
            raise NotFoundError(f"Goal with ID {goal_id} was not found.")
        return GoalResponse.model_validate(row)

    def list_goals(
        self,
        status: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[GoalResponse]:
        rows = self.goal_repo.list_all(status=status, search=search)
        return [GoalResponse.model_validate(r) for r in rows]

    def update_goal(self, goal_id: int, payload: GoalUpdate) -> GoalResponse:
        existing = self.get_goal(goal_id)
        changes = {}

        if payload.title is not None and payload.title != existing.title:
            changes["title"] = payload.title
        if payload.description is not None and payload.description != existing.description:
            changes["description"] = payload.description
        if payload.clear_target_date and existing.target_date is not None:
            changes["target_date"] = None
        elif payload.target_date is not None and payload.target_date != existing.target_date:
            changes["target_date"] = payload.target_date

        new_progress = payload.progress if payload.progress is not None else existing.progress
        new_status = payload.status if payload.status is not None else existing.status

        if payload.status == GoalStatus.COMPLETED and payload.progress is None:
            new_progress = 100
        elif payload.progress == 100 and payload.status is None and existing.status == GoalStatus.ACTIVE:
            new_status = GoalStatus.COMPLETED

        if new_progress != existing.progress:
            changes["progress"] = new_progress
        if new_status != existing.status:
            changes["status"] = new_status.value

        if changes:
            self.goal_repo.update(goal_id, changes)
            if "progress" in changes and len(changes) == 1:
                action = "goal_progress_updated"
                desc = f"Updated progress for goal '{existing.title}' from {existing.progress}% to {new_progress}%."
            elif changes.get("status") == GoalStatus.COMPLETED.value:
                action = "goal_completed"
                desc = f"Completed goal '{changes.get('title', existing.title)}' (100%)."
            else:
                action = "goal_updated"
                desc = f"Updated goal '{changes.get('title', existing.title)}'."
            self.activity_service.record(
                entity_type="goal",
                entity_id=goal_id,
                action=action,
                description=desc,
                metadata={"changes": changes},
            )
        return self.get_goal(goal_id)

    def delete_goal(self, goal_id: int) -> None:
        existing = self.get_goal(goal_id)
        self.goal_repo.delete(goal_id)
        self.activity_service.record(
            entity_type="goal",
            entity_id=goal_id,
            action="goal_deleted",
            description=f"Deleted goal '{existing.title}'.",
            metadata={"title": existing.title},
        )
