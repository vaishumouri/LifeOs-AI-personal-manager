"""Pydantic schemas for task management and prioritization."""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TaskPriority(str, Enum):
    """Allowed priority levels for a task."""

    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class TaskStatus(str, Enum):
    """Allowed lifecycle statuses for a task."""

    PENDING = "Pending"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"


def _normalize_deadline(value: Optional[date | datetime | str]) -> Optional[str]:
    """Validate and normalize deadline values to ISO YYYY-MM-DD format."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    text = str(value).strip()
    if not text:
        return None
    # Support YYYY-MM-DD or full ISO datetime strings
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        try:
            return datetime.fromisoformat(text.replace("Z", "+00:00")).date().isoformat()
        except ValueError as exc:
            raise ValueError("Deadline must be a valid date in YYYY-MM-DD format.") from exc


class TaskCreate(BaseModel):
    """Validation model for creating a new task."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(..., min_length=1, max_length=150, description="Short task title.")
    description: str = Field(default="", max_length=1500, description="Optional task details.")
    priority: TaskPriority = Field(default=TaskPriority.MEDIUM)
    status: TaskStatus = Field(default=TaskStatus.PENDING)
    deadline: Optional[str] = Field(default=None, description="Optional due date (YYYY-MM-DD).")
    estimated_duration_minutes: int = Field(
        default=30,
        ge=5,
        le=1440,
        description="Estimated duration in minutes (5 to 1440).",
    )
    goal_id: Optional[int] = Field(default=None, ge=1, description="Optional linked goal ID.")

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Task title cannot be empty.")
        return cleaned

    @field_validator("deadline", mode="before")
    @classmethod
    def validate_deadline(cls, value: Optional[date | datetime | str]) -> Optional[str]:
        return _normalize_deadline(value)


class TaskUpdate(BaseModel):
    """Validation model for updating an existing task (partial updates allowed)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: Optional[str] = Field(default=None, min_length=1, max_length=150)
    description: Optional[str] = Field(default=None, max_length=1500)
    priority: Optional[TaskPriority] = None
    status: Optional[TaskStatus] = None
    deadline: Optional[str] = None
    estimated_duration_minutes: Optional[int] = Field(default=None, ge=5, le=1440)
    goal_id: Optional[int] = Field(default=None, ge=1)
    clear_deadline: bool = False
    clear_goal: bool = False
    change_reason: str = Field(default="", max_length=300)

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Task title cannot be empty.")
        return cleaned

    @field_validator("deadline", mode="before")
    @classmethod
    def validate_deadline(cls, value: Optional[date | datetime | str]) -> Optional[str]:
        return _normalize_deadline(value)


class TaskResponse(BaseModel):
    """Read model representing a persisted task with computed flags."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str = ""
    priority: TaskPriority
    status: TaskStatus
    deadline: Optional[str] = None
    estimated_duration_minutes: int
    goal_id: Optional[int] = None
    goal_title: Optional[str] = None
    completed_at: Optional[str] = None
    reschedule_count: int = 0
    is_overdue: bool = False
    created_at: str
    updated_at: str


class PrioritizedTask(BaseModel):
    """Output model for the deterministic smart task prioritization engine."""

    task_id: int
    title: str
    priority: TaskPriority
    status: TaskStatus
    deadline: Optional[str] = None
    estimated_duration_minutes: int
    goal_id: Optional[int] = None
    goal_title: Optional[str] = None
    is_overdue: bool = False
    score: float = Field(..., ge=0.0, le=100.0)
    category: str
    reason: str
