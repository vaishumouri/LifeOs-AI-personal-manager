"""Daily planning service combining deterministic scheduling and optional AI notes."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Callable, Dict, List, Optional

from src.database.repositories import DailyPlanRepository
from src.exceptions import NotFoundError
from src.schemas.planner import (
    DailyPlanItemSchema,
    DailyPlanRequest,
    DailyPlanResponse,
    UnscheduledTaskSchema,
)
from src.services.activity_service import ActivityService
from src.services.prioritization_service import PrioritizationService
from src.services.task_service import TaskService


def _parse_start_datetime(plan_date: str, start_time: str) -> datetime:
    d = date.fromisoformat(plan_date)
    hour, minute = [int(p) for p in start_time.split(":")]
    return datetime(d.year, d.month, d.day, hour, minute)


def _format_hhmm(dt: datetime) -> str:
    return dt.strftime("%H:%M")


class PlannerService:
    """Generates time-bounded daily schedules without modifying saved tasks."""

    def __init__(
        self,
        task_service: TaskService,
        prioritization_service: PrioritizationService,
        plan_repo: DailyPlanRepository,
        activity_service: ActivityService,
    ) -> None:
        self.task_service = task_service
        self.prioritization_service = prioritization_service
        self.plan_repo = plan_repo
        self.activity_service = activity_service

    def generate_plan(
        self,
        request: DailyPlanRequest,
        ai_notes_provider: Optional[Callable[[Dict[str, object]], str]] = None,
        save: bool = True,
    ) -> DailyPlanResponse:
        """Build a non-overlapping schedule strictly within `request.available_hours`."""
        plan_date_obj = date.fromisoformat(request.plan_date)
        all_tasks = self.task_service.list_tasks(reference_date=plan_date_obj)
        ranked = self.prioritization_service.prioritize_tasks(all_tasks, reference_date=plan_date_obj)

        budget_minutes = request.available_minutes
        used_minutes = 0
        cursor = _parse_start_datetime(request.plan_date, request.start_time)

        scheduled_items: List[DailyPlanItemSchema] = []
        unscheduled: List[UnscheduledTaskSchema] = []
        scheduled_task_ids: set[int] = set()

        for task in ranked:
            # Enforce uniqueness strictly (BRD Rule #7)
            if task.task_id in scheduled_task_ids:
                continue

            break_needed = request.break_minutes if scheduled_items else 0
            needed = task.estimated_duration_minutes + break_needed

            if used_minutes + needed <= budget_minutes:
                if break_needed:
                    cursor += timedelta(minutes=break_needed)
                    used_minutes += break_needed

                start_str = _format_hhmm(cursor)
                end_dt = cursor + timedelta(minutes=task.estimated_duration_minutes)
                end_str = _format_hhmm(end_dt)

                scheduled_items.append(
                    DailyPlanItemSchema(
                        task_id=task.task_id,
                        task_title=task.title,
                        suggested_start=start_str,
                        suggested_end=end_str,
                        duration_minutes=task.estimated_duration_minutes,
                        priority=task.priority,
                        priority_score=task.score,
                        reason=task.reason,
                        status="Planned",
                        sort_order=len(scheduled_items),
                    )
                )
                scheduled_task_ids.add(task.task_id)
                cursor = end_dt
                used_minutes += task.estimated_duration_minutes
            else:
                remaining = max(0, budget_minutes - used_minutes)
                unscheduled.append(
                    UnscheduledTaskSchema(
                        task_id=task.task_id,
                        task_title=task.title,
                        priority=task.priority,
                        priority_score=task.score,
                        duration_minutes=task.estimated_duration_minutes,
                        deadline=task.deadline,
                        reason=(
                            f"Requires {task.estimated_duration_minutes}m"
                            + (f" (+{break_needed}m buffer)" if break_needed else "")
                            + f", only {remaining}m remaining in your {request.available_hours:g}h budget."
                        ),
                    )
                )

        remaining_minutes = max(0, budget_minutes - used_minutes)
        if not ranked:
            summary = "No active (Pending or In Progress) tasks were found to schedule."
        else:
            summary = (
                f"Scheduled {len(scheduled_items)} task(s) using {used_minutes} of {budget_minutes} minutes "
                f"({remaining_minutes}m free). "
                f"{len(unscheduled)} task(s) could not fit within available hours."
            )

        ai_notes = ""
        source = "deterministic"
        if request.use_ai_enhancement and ai_notes_provider is not None:
            context_payload = {
                "plan_date": request.plan_date,
                "available_minutes": budget_minutes,
                "total_planned_minutes": used_minutes,
                "remaining_minutes": remaining_minutes,
                "scheduled": [i.model_dump() for i in scheduled_items],
                "unscheduled": [u.model_dump() for u in unscheduled],
            }
            note = ai_notes_provider(context_payload)
            if note:
                ai_notes = note.strip()
                source = "ai_enhanced"

        response = DailyPlanResponse(
            plan_date=request.plan_date,
            start_time=request.start_time,
            available_minutes=budget_minutes,
            total_planned_minutes=used_minutes,
            remaining_minutes=remaining_minutes,
            summary=summary,
            ai_notes=ai_notes,
            source=source,
            items=scheduled_items,
            unscheduled_tasks=unscheduled,
        )

        if save:
            plan_id = self.plan_repo.save_plan(
                plan_date=response.plan_date,
                start_time=response.start_time,
                available_minutes=response.available_minutes,
                total_planned_minutes=response.total_planned_minutes,
                summary=response.summary,
                ai_notes=response.ai_notes,
                source=response.source,
                unscheduled_tasks=[u.model_dump() for u in response.unscheduled_tasks],
                items=[i.model_dump() for i in response.items],
            )
            saved = self.get_plan(plan_id)
            self.activity_service.record(
                entity_type="daily_plan",
                entity_id=plan_id,
                action="daily_plan_generated",
                description=(
                    f"Generated daily plan for {response.plan_date}: "
                    f"{len(response.items)} scheduled, {len(response.unscheduled_tasks)} deferred "
                    f"({source})."
                ),
                metadata={
                    "plan_date": response.plan_date,
                    "scheduled_count": len(response.items),
                    "unscheduled_count": len(response.unscheduled_tasks),
                    "source": source,
                },
            )
            return saved

        return response

    def _map_plan(self, raw: Dict[str, object]) -> DailyPlanResponse:
        available = int(raw["available_minutes"])
        used = int(raw["total_planned_minutes"])
        return DailyPlanResponse(
            id=int(raw["id"]),
            plan_date=str(raw["plan_date"]),
            start_time=str(raw["start_time"]),
            available_minutes=available,
            total_planned_minutes=used,
            remaining_minutes=max(0, available - used),
            summary=str(raw.get("summary", "")),
            ai_notes=str(raw.get("ai_notes", "")),
            source=str(raw.get("source", "deterministic")),
            items=[DailyPlanItemSchema.model_validate(i) for i in raw.get("items", [])],  # type: ignore[arg-type]
            unscheduled_tasks=[
                UnscheduledTaskSchema.model_validate(u)
                for u in raw.get("unscheduled_tasks", [])  # type: ignore[arg-type]
            ],
            created_at=str(raw.get("created_at", "")),
            updated_at=str(raw.get("updated_at", "")),
        )

    def get_plan(self, plan_id: int) -> DailyPlanResponse:
        raw = self.plan_repo.get_plan_with_items(plan_id)
        if raw is None:
            raise NotFoundError(f"Daily plan with ID {plan_id} was not found.")
        return self._map_plan(raw)

    def get_latest_plan_for_date(self, plan_date: str) -> Optional[DailyPlanResponse]:
        raw = self.plan_repo.get_latest_plan_for_date(plan_date)
        return self._map_plan(raw) if raw is not None else None

    def list_plans(self, limit: int = 20) -> List[Dict[str, object]]:
        return self.plan_repo.list_plans(limit=limit)

    def update_plan_item_status(self, item_id: int, status: str) -> bool:
        allowed = {"Planned", "Completed", "Missed", "Skipped"}
        if status not in allowed:
            raise ValueError(f"Invalid plan item status '{status}'.")
        updated = self.plan_repo.update_item_status(item_id, status)
        if updated:
            self.activity_service.record(
                entity_type="daily_plan",
                entity_id=item_id,
                action="plan_item_status_updated",
                description=f"Updated planned item #{item_id} status to '{status}'.",
            )
        return updated

    def delete_plan(self, plan_id: int) -> None:
        existing = self.get_plan(plan_id)
        self.plan_repo.delete_plan(plan_id)
        self.activity_service.record(
            entity_type="daily_plan",
            entity_id=plan_id,
            action="daily_plan_deleted",
            description=f"Deleted daily plan for {existing.plan_date}.",
        )
