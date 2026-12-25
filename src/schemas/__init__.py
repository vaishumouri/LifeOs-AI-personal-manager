"""Pydantic validation schemas for LifeOS."""

from src.schemas.analytics import AnalyticsSnapshot, DashboardMetrics, MissedTaskItem
from src.schemas.assistant import (
    AssistantChatRequest,
    AssistantChatResponse,
    ChatMessageSchema,
    ChatSessionSchema,
    OllamaHealthStatus,
)
from src.schemas.goal import GoalCreate, GoalResponse, GoalStatus, GoalUpdate
from src.schemas.planner import (
    DailyPlanItemSchema,
    DailyPlanRequest,
    DailyPlanResponse,
    UnscheduledTaskSchema,
)
from src.schemas.task import (
    PrioritizedTask,
    TaskCreate,
    TaskPriority,
    TaskResponse,
    TaskStatus,
    TaskUpdate,
)

__all__ = [
    "TaskPriority",
    "TaskStatus",
    "TaskCreate",
    "TaskUpdate",
    "TaskResponse",
    "PrioritizedTask",
    "GoalStatus",
    "GoalCreate",
    "GoalUpdate",
    "GoalResponse",
    "DailyPlanRequest",
    "DailyPlanItemSchema",
    "UnscheduledTaskSchema",
    "DailyPlanResponse",
    "AssistantChatRequest",
    "AssistantChatResponse",
    "ChatSessionSchema",
    "ChatMessageSchema",
    "OllamaHealthStatus",
    "DashboardMetrics",
    "AnalyticsSnapshot",
    "MissedTaskItem",
]
