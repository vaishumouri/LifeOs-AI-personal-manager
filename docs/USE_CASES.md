# Use Cases – LifeOS

**Version:** 1.0

| ID | Use Case | Primary Actor | Preconditions | Main Flow | Postconditions |
|---|---|---|---|---|---|
| UC-01 | View Live Dashboard | User | App started, DB initialized | User opens Dashboard → `DashboardService` queries SQLite → KPI cards, alerts, charts, priorities, and recent activity render. | Live metrics displayed (zero values if DB empty). |
| UC-02 | Create Task | User | App running | User fills Add Task form → Pydantic validates (`TaskCreate`) → `TaskService` persists to SQLite, adds `task_history` and `activity_logs`. | Task visible in My Tasks and Dashboard. |
| UC-03 | Edit / Reschedule Task | User | Task exists | User opens Edit expander → modifies fields/deadline → `TaskUpdate` validates → `TaskService` logs changed fields and increments `reschedule_count` if deadline changed. | Updated task & history saved. |
| UC-04 | Delete Task | User | Task exists | User checks confirmation checkbox → clicks Delete Task → `TaskService` logs deletion snapshot and deletes row. | Task removed; deletion recorded in history/activity. |
| UC-05 | Manage Personal Goal | User | App running | User creates/updates goal with 0–100% progress → `GoalService` validates and persists; linked task counts update dynamically. | Goal progress bar & analytics updated. |
| UC-06 | Review Smart Priorities | User | Active tasks exist | User opens Smart Prioritization tab → `PrioritizationService` computes deterministic 0–100 scores and reasons. | Ranked list excluding Completed/Cancelled tasks. |
| UC-07 | Generate Daily Plan | User | Active tasks exist | User sets date, start time, available hours, break buffer, optional AI commentary → `PlannerService` packs top tasks within budget and lists deferred tasks. | Plan saved to `daily_plans` & `daily_plan_items`; tasks untouched. |
| UC-08 | Detect & Recover Missed Tasks | User | Overdue/missed/rescheduled tasks exist | User opens Missed Task Detection tab → views strictly recorded reasons → optionally confirms manual reschedule or completion. | Only user-confirmed edits are written to SQLite. |
| UC-09 | Chat with AI Assistant | User | Ollama running with `llama3.2:3b` | User asks question → `ContextBuilder` fetches bounded SQLite context → `OllamaClient` calls `/api/chat` → response marked as suggestion and saved in `chat_messages`. | Grounded response displayed & persisted. |
| UC-10 | Use App While Ollama Offline | User | Ollama stopped | User opens AI Assistant → receives clear offline banner + Retry button → switches to Tasks/Goals/Planner/Analytics. | Zero crashes; non-AI modules fully usable. |
| UC-11 | Review Analytics & History | User | App data exists | User selects trend windows on Analytics or filters logs on Activity History. | Charts and chronological logs reflect live DB. |
| UC-12 | Inspect Settings & Diagnostics | User | App running | User views env-driven config, tests Ollama connectivity, applies session overrides, and checks SQLite table counts & FK pragma. | Live diagnostics displayed. |
