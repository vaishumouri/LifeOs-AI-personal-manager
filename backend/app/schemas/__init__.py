"""Pydantic v2 request and response schemas for LifeOS FastAPI."""

from app.schemas.analytics import AnalyticsSnapshot, DashboardMetrics, DashboardResponse, MissedTaskItem
from app.schemas.assistant import (
    AIChatRequest,
    AIChatResponse,
    ChatMessageSchema,
    ChatSessionSchema,
    OllamaHealthStatus,
)
from app.schemas.auth import AuthResponse, AuthStatusResponse, LoginRequest, RegisterRequest, UserResponse
from app.schemas.goal import GoalCreate, GoalProgressPatch, GoalResponse, GoalStatus, GoalUpdate
from app.schemas.planner import (
    DailyPlanItemSchema,
    DailyPlanRequest,
    DailyPlanResponse,
    DailyPlanSaveRequest,
    PlanItemStatusPatch,
    UnscheduledTaskSchema,
)
from app.schemas.task import (
    PrioritizedTask,
    TaskCreate,
    TaskPriority,
    TaskResponse,
    TaskStatus,
    TaskStatusPatch,
    TaskUpdate,
)

__all__ = [
    "TaskPriority",
    "TaskStatus",
    "TaskCreate",
    "TaskUpdate",
    "TaskStatusPatch",
    "TaskResponse",
    "PrioritizedTask",
    "GoalStatus",
    "GoalCreate",
    "GoalUpdate",
    "GoalProgressPatch",
    "GoalResponse",
    "DailyPlanRequest",
    "DailyPlanSaveRequest",
    "DailyPlanItemSchema",
    "PlanItemStatusPatch",
    "UnscheduledTaskSchema",
    "DailyPlanResponse",
    "AIChatRequest",
    "AIChatResponse",
    "ChatSessionSchema",
    "ChatMessageSchema",
    "OllamaHealthStatus",
    "DashboardMetrics",
    "DashboardResponse",
    "AnalyticsSnapshot",
    "MissedTaskItem",
    "RegisterRequest",
    "LoginRequest",
    "UserResponse",
    "AuthResponse",
    "AuthStatusResponse",
]
