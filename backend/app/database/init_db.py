"""Idempotent SQLite schema initialization for LifeOS (preserves existing data)."""

from __future__ import annotations

from pathlib import Path

from app.config import CONFIG
from app.database.connection import DatabaseManager
from app.utils.logging_config import get_logger

logger = get_logger("database.init_db")

SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL CHECK(length(trim(full_name)) > 0),
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS user_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        token_hash TEXT NOT NULL UNIQUE,
        expires_at TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS goals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL CHECK(length(trim(title)) > 0),
        description TEXT NOT NULL DEFAULT '',
        target_date TEXT NULL,
        progress INTEGER NOT NULL DEFAULT 0 CHECK(progress >= 0 AND progress <= 100),
        status TEXT NOT NULL DEFAULT 'Active'
            CHECK(status IN ('Active', 'Completed', 'On Hold', 'Cancelled')),
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL CHECK(length(trim(title)) > 0),
        description TEXT NOT NULL DEFAULT '',
        priority TEXT NOT NULL DEFAULT 'Medium'
            CHECK(priority IN ('Low', 'Medium', 'High')),
        status TEXT NOT NULL DEFAULT 'Pending'
            CHECK(status IN ('Pending', 'In Progress', 'Completed', 'Cancelled')),
        deadline TEXT NULL,
        estimated_duration_minutes INTEGER NOT NULL DEFAULT 30
            CHECK(estimated_duration_minutes > 0 AND estimated_duration_minutes <= 1440),
        goal_id INTEGER NULL,
        completed_at TEXT NULL,
        reschedule_count INTEGER NOT NULL DEFAULT 0 CHECK(reschedule_count >= 0),
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (goal_id) REFERENCES goals(id) ON DELETE SET NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS task_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id INTEGER NULL,
        task_title TEXT NOT NULL DEFAULT '',
        field_name TEXT NOT NULL,
        old_value TEXT NULL,
        new_value TEXT NULL,
        change_reason TEXT NOT NULL DEFAULT '',
        changed_at TEXT NOT NULL,
        FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE SET NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS daily_plans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        plan_date TEXT NOT NULL,
        start_time TEXT NOT NULL,
        available_minutes INTEGER NOT NULL CHECK(available_minutes > 0),
        total_planned_minutes INTEGER NOT NULL DEFAULT 0 CHECK(total_planned_minutes >= 0),
        summary TEXT NOT NULL DEFAULT '',
        ai_notes TEXT NOT NULL DEFAULT '',
        source TEXT NOT NULL DEFAULT 'deterministic'
            CHECK(source IN ('deterministic', 'ai_enhanced')),
        unscheduled_json TEXT NOT NULL DEFAULT '[]',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS daily_plan_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        plan_id INTEGER NOT NULL,
        task_id INTEGER NULL,
        task_title TEXT NOT NULL,
        suggested_start TEXT NOT NULL,
        suggested_end TEXT NOT NULL,
        duration_minutes INTEGER NOT NULL CHECK(duration_minutes > 0),
        priority TEXT NOT NULL CHECK(priority IN ('Low', 'Medium', 'High')),
        priority_score REAL NOT NULL DEFAULT 0,
        reason TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'Planned'
            CHECK(status IN ('Planned', 'Completed', 'Missed', 'Skipped')),
        sort_order INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (plan_id) REFERENCES daily_plans(id) ON DELETE CASCADE,
        FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE SET NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS activity_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        entity_type TEXT NOT NULL,
        entity_id INTEGER NULL,
        action TEXT NOT NULL,
        description TEXT NOT NULL,
        metadata_json TEXT NOT NULL DEFAULT '{}',
        created_at TEXT NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS chat_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL CHECK(length(trim(title)) > 0),
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS chat_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
        content TEXT NOT NULL,
        context_summary TEXT NOT NULL DEFAULT '',
        model_used TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL,
        FOREIGN KEY (session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);",
    "CREATE INDEX IF NOT EXISTS idx_tasks_priority ON tasks(priority);",
    "CREATE INDEX IF NOT EXISTS idx_tasks_deadline ON tasks(deadline);",
    "CREATE INDEX IF NOT EXISTS idx_tasks_goal_id ON tasks(goal_id);",
    "CREATE INDEX IF NOT EXISTS idx_goals_status ON goals(status);",
    "CREATE INDEX IF NOT EXISTS idx_task_history_task_id ON task_history(task_id);",
    "CREATE INDEX IF NOT EXISTS idx_daily_plans_date ON daily_plans(plan_date);",
    "CREATE INDEX IF NOT EXISTS idx_daily_plan_items_plan_id ON daily_plan_items(plan_id);",
    "CREATE INDEX IF NOT EXISTS idx_daily_plan_items_task_id ON daily_plan_items(task_id);",
    """
    CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_plan_task
        ON daily_plan_items(plan_id, task_id)
        WHERE task_id IS NOT NULL;
    """,
    "CREATE INDEX IF NOT EXISTS idx_activity_logs_created_at ON activity_logs(created_at);",
    "CREATE INDEX IF NOT EXISTS idx_activity_logs_entity ON activity_logs(entity_type, entity_id);",
    "CREATE INDEX IF NOT EXISTS idx_chat_messages_session_id ON chat_messages(session_id);",
    "CREATE INDEX IF NOT EXISTS idx_user_sessions_token_hash ON user_sessions(token_hash);",
]


def initialize_database(db_path: Path | str | None = None) -> Path:
    target = Path(db_path) if db_path is not None else CONFIG.database_path
    db = DatabaseManager(target)
    with db.connection() as conn:
        for stmt in SCHEMA_STATEMENTS:
            conn.execute(stmt)
    logger.info("Initialized SQLite database at %s", target)
    return target
