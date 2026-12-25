# Internal Service Interfaces & External HTTP Endpoints

> Migration note: the newer user request adds FastAPI. The migration API is documented in the section **React + FastAPI REST API** below. Earlier content describes the original Streamlit and Ollama interfaces.

**Project:** LifeOS – AI-Powered Personal Life Manager  
**Note:** LifeOS uses Streamlit directly with modular Python services (no FastAPI server). Section 1 documents **internal Python service interfaces**. Section 2 documents the **actual external HTTP/REST endpoints** consumed from local Ollama.

---

## 1. Internal Python Service Interfaces

### 1.1 `TaskService` (`src/services/task_service.py`)
| Method | Inputs | Output | Responsibility |
|---|---|---|---|
| `create_task` | `payload: TaskCreate`, `reference_date: date \| None` | `TaskResponse` | Validate goal FK, insert task, record history & activity |
| `get_task` | `task_id: int`, `reference_date: date \| None` | `TaskResponse` | Fetch task with computed `is_overdue` flag |
| `list_tasks` | `status`, `priority`, `goal_id`, `search`, `overdue_only`, `reference_date` | `List[TaskResponse]` | Search and filter tasks |
| `update_task` | `task_id: int`, `payload: TaskUpdate`, `reference_date: date \| None` | `TaskResponse` | Partial update, reschedule counter, completion timestamp, history & activity |
| `delete_task` | `task_id: int` | `None` | Record deletion snapshot, delete task, log activity |
| `get_task_history` | `task_id: int \| None`, `limit: int` | `List[Dict[str, Any]]` | Retrieve field-level task changes |

### 1.2 `GoalService` (`src/services/goal_service.py`)
| Method | Inputs | Output | Responsibility |
|---|---|---|---|
| `create_goal` | `payload: GoalCreate` | `GoalResponse` | Insert goal (syncs 100% ↔ Completed), log activity |
| `get_goal` | `goal_id: int` | `GoalResponse` | Fetch goal with linked/completed task counts |
| `list_goals` | `status`, `search` | `List[GoalResponse]` | Filter/search goals |
| `update_goal` | `goal_id: int`, `payload: GoalUpdate` | `GoalResponse` | Update goal fields/progress, log activity |
| `delete_goal` | `goal_id: int` | `None` | Delete goal (linked tasks keep `goal_id=NULL`), log activity |

### 1.3 `PrioritizationService` (`src/services/prioritization_service.py`)
| Method | Inputs | Output | Responsibility |
|---|---|---|---|
| `score_task` | `task: TaskResponse`, `reference_date: date \| None` | `PrioritizedTask \| None` | Deterministic 0–100 score; returns `None` for Completed/Cancelled |
| `prioritize_tasks` | `tasks: List[TaskResponse]`, `reference_date: date \| None` | `List[PrioritizedTask]` | Sorted active task recommendations with reasons |

### 1.4 `PlannerService` (`src/services/planner_service.py`)
| Method | Inputs | Output | Responsibility |
|---|---|---|---|
| `generate_plan` | `request: DailyPlanRequest`, `ai_notes_provider`, `save: bool` | `DailyPlanResponse` | Pack top tasks within budget, record unscheduled tasks, optional AI commentary |
| `get_plan` / `get_latest_plan_for_date` | `plan_id: int` / `plan_date: str` | `DailyPlanResponse` | Load persisted daily plan & items |
| `list_plans` | `limit: int` | `List[Dict[str, object]]` | List saved plan summaries |
| `update_plan_item_status` | `item_id: int`, `status: str` | `bool` | Mark plan block `Planned`/`Completed`/`Missed`/`Skipped` |
| `delete_plan` | `plan_id: int` | `None` | Delete saved daily plan (cascades items) |

### 1.5 `MissedTaskService` (`src/services/missed_task_service.py`)
| Method | Inputs | Output | Responsibility |
|---|---|---|---|
| `detect_missed_tasks` | `reference_date: date \| None` | `List[MissedTaskItem]` | Identify overdue, missed plan, and repeatedly rescheduled tasks with factual evidence |

### 1.6 `AnalyticsService` & `DashboardService`
- `AnalyticsService.get_snapshot(days, weeks, reference_date) -> AnalyticsSnapshot`
- `DashboardService.get_metrics(reference_date) -> DashboardMetrics`
- `DashboardService.get_dashboard_data(reference_date) -> Dict[str, Any]`

### 1.7 `ActivityService` (`src/services/activity_service.py`)
- `record(entity_type, entity_id, action, description, metadata) -> int`
- `get_recent(limit, entity_type, action) -> List[Dict[str, Any]]`

### 1.8 `AssistantService` (`src/ai/assistant_service.py`)
- `check_health() -> OllamaHealthStatus`
- `create_session(title) -> ChatSessionSchema`, `list_sessions(limit)`, `delete_session(session_id)`, `get_messages(session_id, limit)`
- `send_message(request: AssistantChatRequest) -> AssistantChatResponse`
- `generate_plan_commentary(plan_payload: Dict[str, object]) -> str`

---

## 2. External HTTP Endpoints (Ollama Local API)

Base URL: `OLLAMA_BASE_URL` (default: `http://localhost:11434`)

### 2.1 `GET /api/tags`
- **Purpose:** Verify Ollama reachability and list installed models.
- **Success Response (`200 OK`):** `{"models": [{"name": "llama3.2:3b", ...}]}`
- **Errors Handled:** Timeout/connection refused → `OllamaConnectionError`; non-200 or malformed JSON → `OllamaResponseError`.

### 2.2 `POST /api/chat`
- **Purpose:** Send bounded system context, recent history, and user query to Llama 3.2.
- **Request Payload:**
```json
{
  "model": "llama3.2:3b",
  "messages": [
    {"role": "system", "content": "...bounded SQLite context..."},
    {"role": "user", "content": "Which tasks are overdue?"}
  ],
  "stream": false,
  "options": {"temperature": 0.2}
}
```
- **Success Response (`200 OK`):** `{"message": {"role": "assistant", "content": "..."}}`
- **Errors Handled:** Timeout/connection error → `OllamaConnectionError`; HTTP 404 or `"not found"` → `OllamaModelUnavailableError`; malformed JSON or empty `message.content` → `OllamaResponseError`.
## React + FastAPI REST API

Base URL: `http://127.0.0.1:8000/api`. FastAPI publishes OpenAPI/Swagger at `/docs`.

| Method | Route | Purpose |
|---|---|---|
| GET | `/health` | API and database health |
| GET | `/auth/status` | Determine whether first-run account setup is needed |
| POST | `/auth/register` | Create the initial local account and session |
| POST | `/auth/login` | Verify credentials and create session |
| GET | `/auth/me` | Read authenticated local user |
| POST | `/auth/logout` | Revoke the current session |
| PATCH | `/auth/email` | Change account email after confirming current password |
| PATCH | `/auth/password` | Change password after confirming current password |
| GET | `/dashboard/summary` | Live dashboard aggregates |
| GET | `/dashboard/recent-activity` | Recent activity |
| GET/POST | `/tasks` | Search/list and create tasks |
| GET/PUT/DELETE | `/tasks/{task_id}` | Read, update, and delete task |
| PATCH | `/tasks/{task_id}/status` | Update task status |
| GET/POST | `/goals` | List and create goals |
| GET/PUT/DELETE | `/goals/{goal_id}` | Read, update, and delete goal |
| PATCH | `/goals/{goal_id}/progress` | Update goal progress |
| GET | `/prioritization` | Deterministic task rankings |
| POST | `/planner/generate` | Generate a schedule preview |
| POST | `/planner/save` | Persist user-confirmed plan |
| GET | `/planner`, `/planner/{plan_id}` | List/read saved plans |
| GET | `/analytics/daily`, `/weekly`, `/monthly`, `/overview` | SQLite-backed productivity analytics |
| GET | `/activity` | Filterable activity history |
| GET | `/missed-tasks` | Recorded overdue/missed task evidence |
| GET | `/ai/status` | Ollama/model health |
| POST | `/ai/chat` | Context-aware local Ollama chat |
| GET | `/ai/conversations` | Saved conversation list |
| GET | `/ai/conversations/{session_id}` | Session and messages |

Task/goal/planner payloads use Pydantic schemas in `backend/app/schemas/`. Except health and account status/register/login, routes require a bearer token from the local login flow. Registration closes after the first account. List endpoints currently return either a list or the task pagination envelope as implemented.
