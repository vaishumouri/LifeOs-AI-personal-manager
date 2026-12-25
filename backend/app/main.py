"""FastAPI application and REST endpoints for the React LifeOS client."""
from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import date
from typing import Optional

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.config import CONFIG
from app.database.connection import DatabaseManager
from app.database.init_db import initialize_database
from app.database.repositories import (ActivityRepository, ChatRepository, DailyPlanRepository,
                                       GoalRepository, TaskRepository, UserRepository)
from app.exceptions import AuthenticationError, ConflictError, NotFoundError, ValidationError as DomainValidationError
from app.schemas.auth import (AuthResponse, AuthStatusResponse, EmailChangeRequest, LoginRequest,
                              PasswordChangeRequest, RegisterRequest, UserResponse)
from app.schemas.task import TaskCreate, TaskUpdate, TaskStatusPatch
from app.schemas.goal import GoalCreate, GoalUpdate, GoalProgressPatch
from app.schemas.planner import DailyPlanRequest, DailyPlanSaveRequest
from app.schemas.assistant import AIChatRequest
from app.services.activity_service import ActivityService
from app.services.analytics_service import AnalyticsService
from app.services.auth_service import AuthService
from app.services.dashboard_service import DashboardService
from app.services.goal_service import GoalService
from app.services.missed_task_service import MissedTaskService
from app.services.planner_service import PlannerService
from app.services.prioritization_service import PrioritizationService
from app.services.task_service import TaskService

@asynccontextmanager
async def lifespan(_app: FastAPI):
    initialize_database(CONFIG.database_path)
    yield


app = FastAPI(title="LifeOS API", version="1.0.0", description="Local-first personal productivity API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=list(CONFIG.cors_origins), allow_credentials=True,
                   allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"], allow_headers=["Authorization", "Content-Type"])

PUBLIC_PATHS = {"/api/health", "/api/auth/status", "/api/auth/register", "/api/auth/login"}


@app.middleware("http")
async def require_local_session(request: Request, call_next):
    """Require a valid local session for all application data routes."""
    if request.url.path.startswith("/api/") and request.url.path not in PUBLIC_PATHS:
        if request.method == "OPTIONS":
            return await call_next(request)
        header = request.headers.get("Authorization", "")
        token = header[7:].strip() if header.lower().startswith("bearer ") else ""
        try:
            services()["auth"].get_user_from_token(token)
        except AuthenticationError as exc:
            return JSONResponse(status_code=401, content={"detail": str(exc)})
    return await call_next(request)


def services():
    """Build services around the configured persistent SQLite database."""
    db = DatabaseManager(CONFIG.database_path)
    activity_repo = ActivityRepository(db)
    activity = ActivityService(activity_repo)
    goals_repo, tasks_repo = GoalRepository(db), TaskRepository(db)
    goals = GoalService(goals_repo, activity)
    tasks = TaskService(tasks_repo, goals_repo, activity)
    priority = PrioritizationService()
    plans_repo = DailyPlanRepository(db)
    analytics = AnalyticsService(tasks, goals)
    return {
        "db": db, "activity": activity, "goals": goals, "tasks": tasks,
        "priority": priority, "plans_repo": plans_repo,
        "planner": PlannerService(tasks, priority, plans_repo, activity),
        "missed": MissedTaskService(tasks, plans_repo),
        "analytics": analytics,
        "dashboard": DashboardService(tasks, goals, priority, analytics, activity),
        "chat_repo": ChatRepository(db), "auth": AuthService(UserRepository(db)),
    }


@app.exception_handler(DomainValidationError)
def validation_error_handler(_, exc):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


def get_or_404(value, label: str):
    if value is None:
        raise HTTPException(404, f"{label} not found")
    return value


@app.get("/api/health")
def health():
    return {"status": "ok", "app": CONFIG.app_name, "database": "sqlite"}


@app.get("/api/auth/status", response_model=AuthStatusResponse)
def auth_status():
    return {"has_users": services()["auth"].has_users()}


@app.post("/api/auth/register", response_model=AuthResponse, status_code=201)
def register(payload: RegisterRequest):
    auth = services()["auth"]
    if auth.has_users():
        raise HTTPException(403, "Initial account setup is complete. Sign in instead.")
    try:
        return auth.register(payload)
    except ConflictError as exc:
        raise HTTPException(409, str(exc)) from exc


@app.post("/api/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest):
    try:
        return services()["auth"].login(payload)
    except AuthenticationError as exc:
        raise HTTPException(401, str(exc)) from exc


@app.get("/api/auth/me", response_model=UserResponse)
def current_user(authorization: Optional[str] = Header(default=None)):
    token = authorization[7:].strip() if authorization and authorization.lower().startswith("bearer ") else ""
    try:
        return services()["auth"].get_user_from_token(token)
    except AuthenticationError as exc:
        raise HTTPException(401, str(exc)) from exc


@app.post("/api/auth/logout", status_code=204)
def logout(authorization: Optional[str] = Header(default=None)):
    token = authorization[7:].strip() if authorization and authorization.lower().startswith("bearer ") else ""
    services()["auth"].logout(token)
    return None


@app.patch("/api/auth/email", response_model=UserResponse)
def change_email(payload: EmailChangeRequest, authorization: Optional[str] = Header(default=None)):
    user = current_user(authorization)
    try:
        return services()["auth"].change_email(user, payload.email, payload.current_password)
    except AuthenticationError as exc:
        raise HTTPException(401, str(exc)) from exc
    except ConflictError as exc:
        raise HTTPException(409, str(exc)) from exc


@app.patch("/api/auth/password")
def change_password(payload: PasswordChangeRequest, authorization: Optional[str] = Header(default=None)):
    user = current_user(authorization)
    try:
        services()["auth"].change_password(user, payload.current_password, payload.new_password)
    except AuthenticationError as exc:
        raise HTTPException(401, str(exc)) from exc
    return {"message": "Password updated successfully."}


@app.get("/api/dashboard/summary")
def dashboard_summary():
    return services()["dashboard"].get_summary()


@app.get("/api/dashboard/recent-activity")
def recent_activity(limit: int = Query(20, ge=1, le=100)):
    return services()["activity"].get_recent(limit=limit)


@app.post("/api/tasks", status_code=201)
def create_task(payload: TaskCreate):
    return services()["tasks"].create_task(payload)


@app.get("/api/tasks")
def list_tasks(status: Optional[str] = None, priority: Optional[str] = None,
               goal_id: Optional[int] = Query(None, ge=1), search: Optional[str] = None,
               overdue_only: bool = False, limit: int = Query(200, ge=1, le=500), offset: int = Query(0, ge=0)):
    result = services()["tasks"].list_tasks(status=status, priority=priority, goal_id=goal_id,
                                               search=search, overdue_only=overdue_only)
    return {"items": result[offset:offset + limit], "total": len(result), "limit": limit, "offset": offset}


@app.get("/api/tasks/{task_id}")
def get_task(task_id: int):
    try:
        return services()["tasks"].get_task(task_id)
    except NotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.put("/api/tasks/{task_id}")
def update_task(task_id: int, payload: TaskUpdate):
    try:
        return services()["tasks"].update_task(task_id, payload)
    except NotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.patch("/api/tasks/{task_id}/status")
def patch_task_status(task_id: int, payload: TaskStatusPatch):
    try:
        return services()["tasks"].update_task(task_id, TaskUpdate(status=payload.status, change_reason=payload.change_reason))
    except NotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.delete("/api/tasks/{task_id}", status_code=204)
def delete_task(task_id: int):
    try:
        services()["tasks"].delete_task(task_id)
    except NotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.post("/api/goals", status_code=201)
def create_goal(payload: GoalCreate):
    return services()["goals"].create_goal(payload)


@app.get("/api/goals")
def list_goals(status: Optional[str] = None, search: Optional[str] = None):
    return services()["goals"].list_goals(status=status, search=search)


@app.get("/api/goals/{goal_id}")
def get_goal(goal_id: int):
    try:
        return services()["goals"].get_goal(goal_id)
    except NotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.put("/api/goals/{goal_id}")
def update_goal(goal_id: int, payload: GoalUpdate):
    try:
        return services()["goals"].update_goal(goal_id, payload)
    except NotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.patch("/api/goals/{goal_id}/progress")
def patch_goal_progress(goal_id: int, payload: GoalProgressPatch):
    try:
        return services()["goals"].update_goal(goal_id, GoalUpdate(progress=payload.progress))
    except NotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.delete("/api/goals/{goal_id}", status_code=204)
def delete_goal(goal_id: int):
    try:
        services()["goals"].delete_goal(goal_id)
    except NotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.get("/api/prioritization")
def prioritization():
    svc = services()
    return svc["priority"].prioritize_tasks(svc["tasks"].list_tasks())


@app.post("/api/planner/generate")
def generate_plan(payload: DailyPlanRequest):
    return services()["planner"].generate_plan(payload, save=False)


@app.post("/api/planner/save", status_code=201)
def save_plan(payload: DailyPlanSaveRequest):
    return services()["planner"].save_plan(payload)


@app.get("/api/planner")
def list_plans(limit: int = Query(50, ge=1, le=200)):
    return services()["plans_repo"].list_plans(limit)


@app.get("/api/planner/{plan_id}")
def get_plan(plan_id: int):
    return get_or_404(services()["plans_repo"].get_plan_with_items(plan_id), "Plan")


@app.get("/api/analytics/daily")
def analytics_daily(days: int = Query(14, ge=1, le=365)):
    return services()["analytics"].get_snapshot(days=days, weeks=1, months=1).daily_completion_trend


@app.get("/api/analytics/weekly")
def analytics_weekly(weeks: int = Query(8, ge=1, le=104)):
    return services()["analytics"].get_snapshot(days=14, weeks=weeks, months=1).weekly_completion_trend


@app.get("/api/analytics/monthly")
def analytics_monthly(months: int = Query(6, ge=1, le=60)):
    return services()["analytics"].get_snapshot(days=14, weeks=6, months=months).monthly_completion_trend


@app.get("/api/analytics/overview")
def analytics_overview():
    return services()["analytics"].get_snapshot()


@app.get("/api/activity")
def activity(limit: int = Query(100, ge=1, le=500), entity_type: Optional[str] = None,
             action: Optional[str] = None, start_date: Optional[str] = None, end_date: Optional[str] = None):
    return services()["activity"].get_recent(limit, entity_type, action, start_date, end_date)


@app.get("/api/missed-tasks")
def missed_tasks():
    return services()["missed"].detect_missed_tasks()


@app.get("/api/ai/status")
def ai_status():
    import requests
    try:
        response = requests.get(f"{CONFIG.ollama_base_url}/api/tags", timeout=3)
        response.raise_for_status()
        models = [m.get("name", "") for m in response.json().get("models", [])]
        available = any(m == CONFIG.ollama_model or m.startswith(CONFIG.ollama_model + ":") for m in models)
        return {"is_available": True, "model_available": available, "configured_model": CONFIG.ollama_model,
                "available_models": models, "message": "Ready" if available else f"Model missing: ollama pull {CONFIG.ollama_model}"}
    except (requests.RequestException, ValueError):
        return {"is_available": False, "model_available": False, "configured_model": CONFIG.ollama_model,
                "available_models": [], "message": "Ollama is offline. Core LifeOS features remain available."}


@app.post("/api/ai/chat")
def ai_chat(payload: AIChatRequest):
    """Send a bounded, factual context and user message to local Ollama."""
    import json
    import requests
    svc = services()
    health = ai_status()
    if not health["model_available"]:
        raise HTTPException(503, health["message"])
    tasks = svc["tasks"].list_tasks(search=payload.message[:80])[:10]
    if not tasks:
        tasks = svc["tasks"].list_tasks()[:10]
    goals = svc["goals"].list_goals()[:8]
    context = {"tasks": [t.model_dump(mode="json") for t in tasks],
               "goals": [g.model_dump(mode="json") for g in goals],
               "summary": svc["dashboard"].get_metrics().model_dump()}
    repo = svc["chat_repo"]
    session_id = payload.session_id or repo.create_session(payload.message[:60])
    if repo.get_session(session_id) is None:
        raise HTTPException(404, "Conversation not found")
    history = repo.list_messages(session_id, limit=8)
    prompt = ("Answer using only the application context below. If a fact is absent, say so. "
              "Do not claim suggestions have been saved. Context: " + json.dumps(context))[:6000]
    messages = [{"role": "system", "content": prompt}]
    messages += [{"role": m["role"], "content": m["content"]} for m in history if m["role"] in ("user", "assistant")]
    messages.append({"role": "user", "content": payload.message})
    try:
        response = requests.post(f"{CONFIG.ollama_base_url}/api/chat", json={"model": CONFIG.ollama_model, "messages": messages, "stream": False}, timeout=CONFIG.ollama_timeout_seconds)
        response.raise_for_status()
        answer = str(response.json().get("message", {}).get("content", "")).strip()
        if not answer:
            raise ValueError("Empty assistant response")
    except (requests.RequestException, ValueError) as exc:
        raise HTTPException(503, "Ollama could not complete the request. Check its connection and retry.") from exc
    repo.add_message(session_id, "user", payload.message)
    repo.add_message(session_id, "assistant", answer, context_summary=f"{len(tasks)} tasks, {len(goals)} goals", model_used=CONFIG.ollama_model)
    return {"session_id": session_id, "user_message": payload.message, "assistant_message": answer,
            "model_used": CONFIG.ollama_model, "context_summary": f"Used {len(tasks)} tasks and {len(goals)} goals", "is_suggestion_only": True}


@app.get("/api/ai/conversations")
def conversations():
    return services()["chat_repo"].list_sessions()


@app.get("/api/ai/conversations/{session_id}")
def conversation(session_id: int):
    repo = services()["chat_repo"]
    get_or_404(repo.get_session(session_id), "Conversation")
    return {"session": repo.get_session(session_id), "messages": repo.list_messages(session_id)}
