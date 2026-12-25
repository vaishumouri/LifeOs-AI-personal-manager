"""Pydantic schemas for the AI Daily Planner module."""

from __future__ import annotations

from datetime import date
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.schemas.task import TaskPriority


class DailyPlanRequest(BaseModel):
    """Request parameters for generating a daily schedule."""

    model_config = ConfigDict(str_strip_whitespace=True)

    plan_date: str = Field(..., description="Target date (YYYY-MM-DD).")
    start_time: str = Field(default="09:00", description="Day start time (HH:MM, 24-hour).")
    available_hours: float = Field(
        default=6.0,
        gt=0.0,
        le=16.0,
        description="Hours available to schedule (0.25 to 16).",
    )
    break_minutes: int = Field(
        default=10,
        ge=0,
        le=60,
        description="Optional buffer minutes between tasks.",
    )
    use_ai_enhancement: bool = Field(
        default=False,
        description="Whether to request optional Ollama commentary on the schedule.",
    )

    @field_validator("plan_date", mode="before")
    @classmethod
    def validate_plan_date(cls, value: date | str) -> str:
        if isinstance(value, date):
            return value.isoformat()
        text = str(value).strip()
        try:
            return date.fromisoformat(text).isoformat()
        except ValueError as exc:
            raise ValueError("Plan date must be a valid date in YYYY-MM-DD format.") from exc

    @field_validator("start_time")
    @classmethod
    def validate_start_time(cls, value: str) -> str:
        parts = value.strip().split(":")
        if len(parts) != 2:
            raise ValueError("Start time must use HH:MM 24-hour format.")
        try:
            hour, minute = int(parts[0]), int(parts[1])
        except ValueError as exc:
            raise ValueError("Start time must contain valid numbers (HH:MM).") from exc
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            raise ValueError("Start time must be between 00:00 and 23:59.")
        return f"{hour:02d}:{minute:02d}"

    @property
    def available_minutes(self) -> int:
        return max(1, int(round(self.available_hours * 60)))


class DailyPlanItemSchema(BaseModel):
    """A single scheduled task block within a daily plan."""

    id: Optional[int] = None
    plan_id: Optional[int] = None
    task_id: Optional[int] = None
    task_title: str
    suggested_start: str
    suggested_end: str
    duration_minutes: int = Field(..., gt=0)
    priority: TaskPriority
    priority_score: float = Field(default=0.0, ge=0.0, le=100.0)
    reason: str
    status: str = "Planned"
    sort_order: int = 0


class UnscheduledTaskSchema(BaseModel):
    """A task that could not fit into the available hours."""

    task_id: int
    task_title: str
    priority: TaskPriority
    priority_score: float
    duration_minutes: int
    deadline: Optional[str] = None
    reason: str


class DailyPlanResponse(BaseModel):
    """Generated or persisted daily plan response."""

    id: Optional[int] = None
    plan_date: str
    start_time: str
    available_minutes: int
    total_planned_minutes: int
    remaining_minutes: int
    summary: str
    ai_notes: str = ""
    source: str = "deterministic"
    items: List[DailyPlanItemSchema] = Field(default_factory=list)
    unscheduled_tasks: List[UnscheduledTaskSchema] = Field(default_factory=list)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
