"""Pydantic schemas for personal goal management."""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class GoalStatus(str, Enum):
    ACTIVE = "Active"
    COMPLETED = "Completed"
    ON_HOLD = "On Hold"
    CANCELLED = "Cancelled"


def _normalize_target_date(value: Optional[date | datetime | str]) -> Optional[str]:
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
    except ValueError as exc:
        raise ValueError("Target date must be a valid date in YYYY-MM-DD format.") from exc


class GoalCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(..., min_length=1, max_length=150)
    description: str = Field(default="", max_length=1500)
    target_date: Optional[str] = None
    progress: int = Field(default=0, ge=0, le=100)
    status: GoalStatus = Field(default=GoalStatus.ACTIVE)

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, v: str) -> str:
        c = v.strip()
        if not c:
            raise ValueError("Goal title cannot be empty.")
        return c

    @field_validator("target_date", mode="before")
    @classmethod
    def check_target(cls, v: Optional[date | datetime | str]) -> Optional[str]:
        return _normalize_target_date(v)


class GoalUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: Optional[str] = Field(default=None, min_length=1, max_length=150)
    description: Optional[str] = Field(default=None, max_length=1500)
    target_date: Optional[str] = None
    progress: Optional[int] = Field(default=None, ge=0, le=100)
    status: Optional[GoalStatus] = None
    clear_target_date: bool = False

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        c = v.strip()
        if not c:
            raise ValueError("Goal title cannot be empty.")
        return c

    @field_validator("target_date", mode="before")
    @classmethod
    def check_target(cls, v: Optional[date | datetime | str]) -> Optional[str]:
        return _normalize_target_date(v)


class GoalProgressPatch(BaseModel):
    progress: int = Field(..., ge=0, le=100)


class GoalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str = ""
    target_date: Optional[str] = None
    progress: int = Field(..., ge=0, le=100)
    status: GoalStatus
    linked_task_count: int = 0
    completed_task_count: int = 0
    created_at: str
    updated_at: str
