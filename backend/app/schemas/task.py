"""Pydantic schemas for task management and prioritization."""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TaskPriority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class TaskStatus(str, Enum):
    PENDING = "Pending"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"


def _normalize_deadline(value: Optional[date | datetime | str]) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    text = str(value).strip()
    if not text:
        return None
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        try:
            return datetime.fromisoformat(text.replace("Z", "+00:00")).date().isoformat()
        except ValueError as exc:
            raise ValueError("Deadline must be a valid date in YYYY-MM-DD format.") from exc


class TaskCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(..., min_length=1, max_length=150)
    description: str = Field(default="", max_length=1500)
    priority: TaskPriority = Field(default=TaskPriority.MEDIUM)
    status: TaskStatus = Field(default=TaskStatus.PENDING)
    deadline: Optional[str] = None
    estimated_duration_minutes: int = Field(default=30, ge=5, le=1440)
    goal_id: Optional[int] = Field(default=None, ge=1)

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, v: str) -> str:
        c = v.strip()
        if not c:
            raise ValueError("Task title cannot be empty.")
        return c

    @field_validator("deadline", mode="before")
    @classmethod
    def check_deadline(cls, v: Optional[date | datetime | str]) -> Optional[str]:
        return _normalize_deadline(v)


class TaskUpdate(BaseModel):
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
    def title_not_blank(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        c = v.strip()
        if not c:
            raise ValueError("Task title cannot be empty.")
        return c

    @field_validator("deadline", mode="before")
    @classmethod
    def check_deadline(cls, v: Optional[date | datetime | str]) -> Optional[str]:
        return _normalize_deadline(v)


class TaskStatusPatch(BaseModel):
    status: TaskStatus
    change_reason: str = Field(default="", max_length=300)


class TaskResponse(BaseModel):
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
