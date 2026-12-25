"""Dependency container wiring repositories, services, and AI clients."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from config import AppConfig, CONFIG
from src.ai.assistant_service import AssistantService
from src.ai.context_builder import ContextBuilder
from src.ai.ollama_client import OllamaClient
from src.database.connection import DatabaseManager
from src.database.init_db import initialize_database
from src.database.repositories import (
    ActivityRepository,
    ChatRepository,
    DailyPlanRepository,
    GoalRepository,
    TaskRepository,
)
from src.services.activity_service import ActivityService
from src.services.analytics_service import AnalyticsService
from src.services.dashboard_service import DashboardService
from src.services.goal_service import GoalService
from src.services.missed_task_service import MissedTaskService
from src.services.planner_service import PlannerService
from src.services.prioritization_service import PrioritizationService
from src.services.task_service import TaskService


@dataclass
class ServiceContainer:
    """Central bundle of initialized LifeOS services."""

    config: AppConfig
    db: DatabaseManager
    activity: ActivityService
    goals: GoalService
    tasks: TaskService
    prioritization: PrioritizationService
    missed_tasks: MissedTaskService
    planner: PlannerService
    analytics: AnalyticsService
    dashboard: DashboardService
    ollama_client: OllamaClient
    context_builder: ContextBuilder
    assistant: AssistantService


def build_services(
    db_path: Optional[Path | str] = None,
    config: Optional[AppConfig] = None,
    ollama_base_url: Optional[str] = None,
    ollama_model: Optional[str] = None,
) -> ServiceContainer:
    """Initialize SQLite schema (non-destructively) and return wired services."""
    cfg = config or CONFIG
    target_db = Path(db_path) if db_path is not None else cfg.database_path
    initialize_database(target_db)

    db = DatabaseManager(target_db)
    goal_repo = GoalRepository(db)
    task_repo = TaskRepository(db)
    plan_repo = DailyPlanRepository(db)
    activity_repo = ActivityRepository(db)
    chat_repo = ChatRepository(db)

    activity = ActivityService(activity_repo)
    goals = GoalService(goal_repo, activity)
    tasks = TaskService(task_repo, goal_repo, activity)
    prioritization = PrioritizationService()
    missed_tasks = MissedTaskService(tasks, plan_repo)
    planner = PlannerService(tasks, prioritization, plan_repo, activity)
    analytics = AnalyticsService(tasks, goals)
    dashboard = DashboardService(tasks, goals, prioritization, analytics, activity)

    ollama_client = OllamaClient(
        base_url=ollama_base_url or cfg.ollama_base_url,
        model=ollama_model or cfg.ollama_model,
        timeout_seconds=cfg.ollama_timeout_seconds,
    )
    context_builder = ContextBuilder(
        task_service=tasks,
        goal_service=goals,
        prioritization_service=prioritization,
        missed_task_service=missed_tasks,
        planner_service=planner,
        dashboard_service=dashboard,
        analytics_service=analytics,
        activity_service=activity,
        config=cfg,
    )
    assistant = AssistantService(
        ollama_client=ollama_client,
        context_builder=context_builder,
        chat_repo=chat_repo,
        activity_service=activity,
        config=cfg,
    )

    return ServiceContainer(
        config=cfg,
        db=db,
        activity=activity,
        goals=goals,
        tasks=tasks,
        prioritization=prioritization,
        missed_tasks=missed_tasks,
        planner=planner,
        analytics=analytics,
        dashboard=dashboard,
        ollama_client=ollama_client,
        context_builder=context_builder,
        assistant=assistant,
    )
