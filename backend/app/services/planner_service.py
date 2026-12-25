"""Daily planning service supporting preview-first generation and explicit save."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Callable, Dict, List, Optional

from app.database.repositories import DailyPlanRepository
from app.exceptions import NotFoundError
from app.schemas.planner import (
    DailyPlanItemSchema,
    DailyPlanRequest,
    DailyPlanResponse,
    DailyPlanSaveRequest,
    UnscheduledTaskSchema,
)
from app.services.activity_service import ActivityService
from app.services.prioritization_service import PrioritizationService
from app.services.task_service import TaskService


def _parse_start(plan_date: str, start_time: str) -> datetime:
    d = date.fromisoformat(plan_date)
    h, m = [int(p) for p in start_time.split(":")]
    return datetime(d.year, d.month, d.day, h, m)


class PlannerService:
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
        save: bool = False,
    ) -> DailyPlanResponse:
        plan_date_obj = date.fromisoformat(request.plan_date)
        all_tasks = self.task_service.list_tasks(reference_date=plan_date_obj)
        if request.task_ids:
            allowed = set(request.task_ids)
            all_tasks = [t for t in all_tasks if t.id in allowed]
        ranked = self.prioritization_service.prioritize_tasks(all_tasks, reference_date=plan_date_obj)

        budget = request.available_minutes
        used = 0
        cursor = _parse_start(request.plan_date, request.start_time)
        items: List[DailyPlanItemSchema] = []
        unscheduled: List[UnscheduledTaskSchema] = []
        seen: set[int] = set()

        for t in ranked:
            if t.task_id in seen:
                continue
            buf = request.break_minutes if items else 0
            needed = t.estimated_duration_minutes + buf
            if used + needed <= budget:
                if buf:
                    cursor += timedelta(minutes=buf)
                    used += buf
                s_str = cursor.strftime("%H:%M")
                end_dt = cursor + timedelta(minutes=t.estimated_duration_minutes)
                e_str = end_dt.strftime("%H:%M")
                items.append(
                    DailyPlanItemSchema(
                        task_id=t.task_id,
                        task_title=t.title,
                        suggested_start=s_str,
                        suggested_end=e_str,
                        duration_minutes=t.estimated_duration_minutes,
                        priority=t.priority,
                        priority_score=t.score,
                        reason=t.reason,
                        status="Planned",
                        sort_order=len(items),
                    )
                )
                seen.add(t.task_id)
                cursor = end_dt
                used += t.estimated_duration_minutes
            else:
                rem = max(0, budget - used)
                unscheduled.append(
                    UnscheduledTaskSchema(
                        task_id=t.task_id,
                        task_title=t.title,
                        priority=t.priority,
                        priority_score=t.score,
                        duration_minutes=t.estimated_duration_minutes,
                        deadline=t.deadline,
                        reason=f"Requires {t.estimated_duration_minutes}m"
                        + (f" (+{buf}m buffer)" if buf else "")
                        + f", only {rem}m left in {request.available_hours:g}h budget.",
                    )
                )

        rem_total = max(0, budget - used)
        summary = (
            "No active (Pending or In Progress) tasks available to schedule."
            if not ranked
            else f"Scheduled {len(items)} task(s) using {used}/{budget} min ({rem_total}m free). {len(unscheduled)} deferred."
        )

        ai_notes, source = "", "deterministic"
        if request.use_ai_enhancement and ai_notes_provider is not None:
            note = ai_notes_provider(
                {
                    "plan_date": request.plan_date,
                    "available_minutes": budget,
                    "total_planned_minutes": used,
                    "remaining_minutes": rem_total,
                    "scheduled": [i.model_dump() for i in items],
                    "unscheduled": [u.model_dump() for u in unscheduled],
                }
            )
            if note:
                ai_notes, source = note.strip(), "ai_enhanced"

        response = DailyPlanResponse(
            plan_date=request.plan_date,
            start_time=request.start_time,
            available_minutes=budget,
            total_planned_minutes=used,
            remaining_minutes=rem_total,
            summary=summary,
            ai_notes=ai_notes,
            source=source,
            items=items,
            unscheduled_tasks=unscheduled,
        )
        if save:
            return self.save_plan(
                DailyPlanSaveRequest(
                    plan_date=response.plan_date,
                    start_time=response.start_time,
                    available_minutes=response.available_minutes,
                    total_planned_minutes=response.total_planned_minutes,
                    summary=response.summary,
                    ai_notes=response.ai_notes,
                    source=response.source,
                    items=response.items,
                    unscheduled_tasks=response.unscheduled_tasks,
                )
            )
        return response

    def save_plan(self, payload: DailyPlanSaveRequest) -> DailyPlanResponse:
        plan_id = self.plan_repo.save_plan(
            plan_date=payload.plan_date,
            start_time=payload.start_time,
            available_minutes=payload.available_minutes,
            total_planned_minutes=payload.total_planned_minutes,
            summary=payload.summary,
            ai_notes=payload.ai_notes,
            source=payload.source,
            unscheduled_tasks=[u.model_dump() for u in payload.unscheduled_tasks],
            items=[i.model_dump() for i in payload.items],
        )
        saved = self.get_plan(plan_id)
        self.activity_service.record(
            "daily_plan",
            plan_id,
            "daily_plan_generated",
            f"Saved daily plan for {payload.plan_date}: {len(payload.items)} scheduled, {len(payload.unscheduled_tasks)} deferred.",
            {"plan_date": payload.plan_date, "source": payload.source},
        )
        return saved

    def _map(self, raw: Dict[str, object]) -> DailyPlanResponse:
        avail = int(raw["available_minutes"])
        used = int(raw["total_planned_minutes"])
        return DailyPlanResponse(
            id=int(raw["id"]),
            plan_date=str(raw["plan_date"]),
            start_time=str(raw["start_time"]),
            available_minutes=avail,
            total_planned_minutes=used,
            remaining_minutes=max(0, avail - used),
            summary=str(raw.get("summary", "")),
            ai_notes=str(raw.get("ai_notes", "")),
            source=str(raw.get("source", "deterministic")),
            items=[DailyPlanItemSchema.model_validate(i) for i in raw.get("items", [])],  # type: ignore[arg-type]
            unscheduled_tasks=[UnscheduledTaskSchema.model_validate(u) for u in raw.get("unscheduled_tasks", [])],  # type: ignore[arg-type]
            created_at=str(raw.get("created_at", "")),
            updated_at=str(raw.get("updated_at", "")),
        )

    def get_plan(self, plan_id: int) -> DailyPlanResponse:
        raw = self.plan_repo.get_plan_with_items(plan_id)
        if raw is None:
            raise NotFoundError(f"Daily plan with ID {plan_id} was not found.")
        return self._map(raw)

    def get_latest_plan_for_date(self, plan_date: str) -> Optional[DailyPlanResponse]:
        raw = self.plan_repo.get_latest_plan_for_date(plan_date)
        return self._map(raw) if raw is not None else None

    def list_plans(self, limit: int = 25) -> List[Dict[str, object]]:
        return self.plan_repo.list_plans(limit=limit)

    def update_plan_item_status(self, item_id: int, status: str) -> bool:
        updated = self.plan_repo.update_item_status(item_id, status)
        if updated:
            self.activity_service.record("daily_plan", item_id, "plan_item_status_updated", f"Marked plan item #{item_id} as '{status}'.")
        return updated

    def delete_plan(self, plan_id: int) -> None:
        existing = self.get_plan(plan_id)
        self.plan_repo.delete_plan(plan_id)
        self.activity_service.record("daily_plan", plan_id, "daily_plan_deleted", f"Deleted daily plan for {existing.plan_date}.")
