# Database Design – LifeOS

**Version:** 1.0  
**Engine:** SQLite3 (default path: `data/lifeos.db`)  
**Integrity:** `PRAGMA foreign_keys = ON;` and `PRAGMA busy_timeout = 5000;` enabled on every connection.

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    GOALS ||--o{ TASKS : "links (SET NULL)"
    TASKS ||--o{ TASK_HISTORY : "tracks (SET NULL)"
    TASKS ||--o{ DAILY_PLAN_ITEMS : "scheduled in (SET NULL)"
    DAILY_PLANS ||--o{ DAILY_PLAN_ITEMS : "contains (CASCADE)"
    CHAT_SESSIONS ||--o{ CHAT_MESSAGES : "contains (CASCADE)"
```

## 2. Table Specifications

### 2.1 `goals`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Unique goal ID |
| `title` | TEXT | NOT NULL, `length(trim(title)) > 0` | Goal name |
| `description` | TEXT | NOT NULL, DEFAULT `''` | Goal details |
| `target_date` | TEXT | NULL | ISO `YYYY-MM-DD` |
| `progress` | INTEGER | NOT NULL, DEFAULT 0, CHECK `0..100` | Progress % |
| `status` | TEXT | NOT NULL, CHECK IN (`Active`, `Completed`, `On Hold`, `Cancelled`) | Lifecycle status |
| `created_at` | TEXT | NOT NULL | ISO timestamp |
| `updated_at` | TEXT | NOT NULL | ISO timestamp |

### 2.2 `tasks`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Unique task ID |
| `title` | TEXT | NOT NULL, `length(trim(title)) > 0` | Task title |
| `description` | TEXT | NOT NULL, DEFAULT `''` | Task notes |
| `priority` | TEXT | NOT NULL, CHECK IN (`Low`, `Medium`, `High`) | Importance |
| `status` | TEXT | NOT NULL, CHECK IN (`Pending`, `In Progress`, `Completed`, `Cancelled`) | Current state |
| `deadline` | TEXT | NULL | ISO `YYYY-MM-DD` |
| `estimated_duration_minutes` | INTEGER | NOT NULL, CHECK `1..1440` | Duration in minutes |
| `goal_id` | INTEGER | NULL, FK → `goals(id)` ON DELETE SET NULL | Optional linked goal |
| `completed_at` | TEXT | NULL | Set when status becomes `Completed` |
| `reschedule_count` | INTEGER | NOT NULL, DEFAULT 0, CHECK `>= 0` | Incremented on deadline edits |
| `created_at` | TEXT | NOT NULL | ISO timestamp |
| `updated_at` | TEXT | NOT NULL | ISO timestamp |

### 2.3 `task_history`
Records field-level creations, edits, deadline reschedules, status changes, and deletions (`task_id` FK → `tasks(id)` `ON DELETE SET NULL`, plus `task_title` snapshot so history remains readable after deletion).

### 2.4 `daily_plans`
Stores generated plan headers (`plan_date`, `start_time`, `available_minutes`, `total_planned_minutes`, `summary`, `ai_notes`, `source` in `deterministic`/`ai_enhanced`, `unscheduled_json`, timestamps).

### 2.5 `daily_plan_items`
Stores scheduled task blocks (`plan_id` FK → `daily_plans(id)` `ON DELETE CASCADE`, `task_id` FK → `tasks(id)` `ON DELETE SET NULL`, `task_title`, `suggested_start`, `suggested_end`, `duration_minutes`, `priority`, `priority_score`, `reason`, `status` in `Planned`/`Completed`/`Missed`/`Skipped`, `sort_order`).  
**Unique partial index `idx_unique_plan_task`** on `(plan_id, task_id) WHERE task_id IS NOT NULL` enforces BRD Rule #7 (no duplicate task per plan).

### 2.6 `activity_logs`
Audit log storing `entity_type`, `entity_id`, `action`, `description`, `metadata_json`, and `created_at`.

### 2.7 `chat_sessions` & `chat_messages`
Persist conversational AI assistant sessions and messages (`session_id` FK → `chat_sessions(id)` `ON DELETE CASCADE`, `role` in `user`/`assistant`/`system`, `content`, `context_summary`, `model_used`, `created_at`).

## 3. Indexes
- `idx_tasks_status`, `idx_tasks_priority`, `idx_tasks_deadline`, `idx_tasks_goal_id`
- `idx_goals_status`
- `idx_task_history_task_id`
- `idx_daily_plans_date`, `idx_daily_plan_items_plan_id`, `idx_daily_plan_items_task_id`, `idx_unique_plan_task`
- `idx_activity_logs_created_at`, `idx_activity_logs_entity`
- `idx_chat_messages_session_id`

## 4. Safe Initialization Strategy
`initialize_database()` in `src/database/init_db.py` executes `CREATE TABLE IF NOT EXISTS` and `CREATE INDEX IF NOT EXISTS` statements inside a transaction on startup. Existing user data is never dropped or overwritten.

## 5. Migration runtime

The FastAPI backend defaults to the same `data/lifeos.db` path so records from the Streamlit version remain visible. Its `backend/app/database/init_db.py` uses idempotent table/index creation and does not drop records. `users` and `user_sessions` support the login flow; sessions store SHA-256 token hashes and passwords are bcrypt-hashed. Do not change the default path to `database/lifeos.db` without an explicit data migration plan.
