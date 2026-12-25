"""Parameterized SQLite3 repositories for LifeOS FastAPI backend."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional

from app.database.connection import DatabaseManager


def now_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


def _row_to_dict(row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
    return dict(row) if row is not None else None


class UserRepository:
    """SQLite repository for `users` and `user_sessions`."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def count_users(self) -> int:
        with self.db.connection() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM users").fetchone()
            return int(row["cnt"]) if row else 0

    def create_user(self, full_name: str, email: str, password_hash: str) -> int:
        ts = now_iso()
        with self.db.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO users (full_name, email, password_hash, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (full_name.strip(), email.strip().lower(), password_hash, ts, ts),
            )
            return int(cur.lastrowid)

    def get_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE email = ?",
                (email.strip().lower(),),
            ).fetchone()
            return _row_to_dict(row)

    def get_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT id, full_name, email, created_at, updated_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            return _row_to_dict(row)

    def update_email(self, user_id: int, email: str) -> bool:
        with self.db.connection() as conn:
            cur = conn.execute(
                "UPDATE users SET email = ?, updated_at = ? WHERE id = ?",
                (email.strip().lower(), now_iso(), user_id),
            )
            return cur.rowcount > 0

    def update_password_hash(self, user_id: int, password_hash: str) -> bool:
        with self.db.connection() as conn:
            cur = conn.execute(
                "UPDATE users SET password_hash = ?, updated_at = ? WHERE id = ?",
                (password_hash, now_iso(), user_id),
            )
            return cur.rowcount > 0

    def create_session(self, user_id: int, token_hash: str, expires_at: str) -> int:
        with self.db.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO user_sessions (user_id, token_hash, expires_at, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (user_id, token_hash, expires_at, now_iso()),
            )
            return int(cur.lastrowid)

    def get_session_user(self, token_hash: str) -> Optional[Dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute(
                """
                SELECT u.id, u.full_name, u.email, u.created_at, u.updated_at, s.expires_at
                FROM user_sessions s
                JOIN users u ON u.id = s.user_id
                WHERE s.token_hash = ?
                """,
                (token_hash,),
            ).fetchone()
            return _row_to_dict(row)

    def delete_session(self, token_hash: str) -> bool:
        with self.db.connection() as conn:
            cur = conn.execute("DELETE FROM user_sessions WHERE token_hash = ?", (token_hash,))
            return cur.rowcount > 0


class GoalRepository:
    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def create(
        self, title: str, description: str, target_date: Optional[str], progress: int, status: str
    ) -> int:
        ts = now_iso()
        with self.db.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO goals (title, description, target_date, progress, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (title, description, target_date, progress, status, ts, ts),
            )
            return int(cur.lastrowid)

    def get_by_id(self, goal_id: int) -> Optional[Dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute(
                """
                SELECT g.*,
                       COUNT(t.id) AS linked_task_count,
                       SUM(CASE WHEN t.status = 'Completed' THEN 1 ELSE 0 END) AS completed_task_count
                FROM goals g
                LEFT JOIN tasks t ON t.goal_id = g.id
                WHERE g.id = ?
                GROUP BY g.id
                """,
                (goal_id,),
            ).fetchone()
            data = _row_to_dict(row)
            if data is not None:
                data["linked_task_count"] = int(data["linked_task_count"] or 0)
                data["completed_task_count"] = int(data["completed_task_count"] or 0)
            return data

    def list_all(self, status: Optional[str] = None, search: Optional[str] = None) -> List[Dict[str, Any]]:
        clauses: List[str] = []
        params: List[Any] = []
        if status and status != "All":
            clauses.append("g.status = ?")
            params.append(status)
        if search and search.strip():
            pat = f"%{search.strip()}%"
            clauses.append("(g.title LIKE ? OR g.description LIKE ?)")
            params.extend([pat, pat])
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT g.*,
                   COUNT(t.id) AS linked_task_count,
                   SUM(CASE WHEN t.status = 'Completed' THEN 1 ELSE 0 END) AS completed_task_count
            FROM goals g
            LEFT JOIN tasks t ON t.goal_id = g.id
            {where_sql}
            GROUP BY g.id
            ORDER BY
                CASE g.status WHEN 'Active' THEN 0 WHEN 'On Hold' THEN 1 WHEN 'Completed' THEN 2 ELSE 3 END,
                COALESCE(g.target_date, '9999-12-31') ASC,
                g.id DESC
        """
        with self.db.connection() as conn:
            rows = conn.execute(sql, params).fetchall()
            out: List[Dict[str, Any]] = []
            for r in rows:
                d = dict(r)
                d["linked_task_count"] = int(d["linked_task_count"] or 0)
                d["completed_task_count"] = int(d["completed_task_count"] or 0)
                out.append(d)
            return out

    def update(self, goal_id: int, fields: Dict[str, Any]) -> bool:
        allowed = {"title", "description", "target_date", "progress", "status"}
        clean = {k: v for k, v in fields.items() if k in allowed}
        if not clean:
            return False
        clean["updated_at"] = now_iso()
        set_sql = ", ".join(f"{k} = ?" for k in clean)
        params = list(clean.values()) + [goal_id]
        with self.db.connection() as conn:
            cur = conn.execute(f"UPDATE goals SET {set_sql} WHERE id = ?", params)
            return cur.rowcount > 0

    def delete(self, goal_id: int) -> bool:
        with self.db.connection() as conn:
            cur = conn.execute("DELETE FROM goals WHERE id = ?", (goal_id,))
            return cur.rowcount > 0


class TaskRepository:
    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def create(
        self,
        title: str,
        description: str,
        priority: str,
        status: str,
        deadline: Optional[str],
        estimated_duration_minutes: int,
        goal_id: Optional[int],
    ) -> int:
        ts = now_iso()
        completed_at = ts if status == "Completed" else None
        with self.db.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO tasks (
                    title, description, priority, status, deadline,
                    estimated_duration_minutes, goal_id, completed_at,
                    reschedule_count, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (title, description, priority, status, deadline, estimated_duration_minutes, goal_id, completed_at, ts, ts),
            )
            return int(cur.lastrowid)

    def get_by_id(self, task_id: int) -> Optional[Dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute(
                """
                SELECT t.*, g.title AS goal_title
                FROM tasks t
                LEFT JOIN goals g ON t.goal_id = g.id
                WHERE t.id = ?
                """,
                (task_id,),
            ).fetchone()
            return _row_to_dict(row)

    def list_all(
        self,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        goal_id: Optional[int] = None,
        search: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses: List[str] = []
        params: List[Any] = []
        if status and status != "All":
            clauses.append("t.status = ?")
            params.append(status)
        if priority and priority != "All":
            clauses.append("t.priority = ?")
            params.append(priority)
        if goal_id is not None:
            clauses.append("t.goal_id = ?")
            params.append(goal_id)
        if search and search.strip():
            pat = f"%{search.strip()}%"
            clauses.append("(t.title LIKE ? OR t.description LIKE ? OR COALESCE(g.title, '') LIKE ?)")
            params.extend([pat, pat, pat])
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT t.*, g.title AS goal_title
            FROM tasks t
            LEFT JOIN goals g ON t.goal_id = g.id
            {where_sql}
            ORDER BY
                CASE t.status WHEN 'In Progress' THEN 0 WHEN 'Pending' THEN 1 WHEN 'Completed' THEN 2 ELSE 3 END,
                COALESCE(t.deadline, '9999-12-31') ASC,
                CASE t.priority WHEN 'High' THEN 0 WHEN 'Medium' THEN 1 ELSE 2 END,
                t.id DESC
        """
        with self.db.connection() as conn:
            return [dict(r) for r in conn.execute(sql, params).fetchall()]

    def update(self, task_id: int, fields: Dict[str, Any]) -> bool:
        allowed = {
            "title",
            "description",
            "priority",
            "status",
            "deadline",
            "estimated_duration_minutes",
            "goal_id",
            "completed_at",
            "reschedule_count",
        }
        clean = {k: v for k, v in fields.items() if k in allowed}
        if not clean:
            return False
        clean["updated_at"] = now_iso()
        set_sql = ", ".join(f"{k} = ?" for k in clean)
        params = list(clean.values()) + [task_id]
        with self.db.connection() as conn:
            cur = conn.execute(f"UPDATE tasks SET {set_sql} WHERE id = ?", params)
            return cur.rowcount > 0

    def delete(self, task_id: int) -> bool:
        with self.db.connection() as conn:
            cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            return cur.rowcount > 0

    def add_history(
        self,
        task_id: Optional[int],
        task_title: str,
        field_name: str,
        old_value: Optional[str],
        new_value: Optional[str],
        change_reason: str = "",
    ) -> int:
        with self.db.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO task_history (
                    task_id, task_title, field_name, old_value, new_value, change_reason, changed_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (task_id, task_title, field_name, old_value, new_value, change_reason, now_iso()),
            )
            return int(cur.lastrowid)

    def list_history(self, task_id: Optional[int] = None, limit: int = 100) -> List[Dict[str, Any]]:
        if task_id is not None:
            sql = "SELECT * FROM task_history WHERE task_id = ? ORDER BY changed_at DESC, id DESC LIMIT ?"
            params: tuple[Any, ...] = (task_id, limit)
        else:
            sql = "SELECT * FROM task_history ORDER BY changed_at DESC, id DESC LIMIT ?"
            params = (limit,)
        with self.db.connection() as conn:
            return [dict(r) for r in conn.execute(sql, params).fetchall()]


class DailyPlanRepository:
    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def save_plan(
        self,
        plan_date: str,
        start_time: str,
        available_minutes: int,
        total_planned_minutes: int,
        summary: str,
        ai_notes: str,
        source: str,
        unscheduled_tasks: List[Dict[str, Any]],
        items: List[Dict[str, Any]],
    ) -> int:
        ts = now_iso()
        with self.db.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO daily_plans (
                    plan_date, start_time, available_minutes, total_planned_minutes,
                    summary, ai_notes, source, unscheduled_json, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    plan_date,
                    start_time,
                    available_minutes,
                    total_planned_minutes,
                    summary,
                    ai_notes,
                    source,
                    json.dumps(unscheduled_tasks),
                    ts,
                    ts,
                ),
            )
            plan_id = int(cur.lastrowid)
            for idx, item in enumerate(items):
                conn.execute(
                    """
                    INSERT INTO daily_plan_items (
                        plan_id, task_id, task_title, suggested_start, suggested_end,
                        duration_minutes, priority, priority_score, reason, status,
                        sort_order, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        plan_id,
                        item.get("task_id"),
                        item["task_title"],
                        item["suggested_start"],
                        item["suggested_end"],
                        item["duration_minutes"],
                        item["priority"],
                        item.get("priority_score", 0.0),
                        item.get("reason", ""),
                        item.get("status", "Planned"),
                        idx,
                        ts,
                        ts,
                    ),
                )
            return plan_id

    def get_plan_with_items(self, plan_id: int) -> Optional[Dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute("SELECT * FROM daily_plans WHERE id = ?", (plan_id,)).fetchone()
            if row is None:
                return None
            plan = dict(row)
            items = conn.execute(
                "SELECT * FROM daily_plan_items WHERE plan_id = ? ORDER BY sort_order ASC, id ASC",
                (plan_id,),
            ).fetchall()
            plan["items"] = [dict(i) for i in items]
            try:
                plan["unscheduled_tasks"] = json.loads(plan.get("unscheduled_json") or "[]")
            except json.JSONDecodeError:
                plan["unscheduled_tasks"] = []
            return plan

    def get_latest_plan_for_date(self, plan_date: str) -> Optional[Dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT id FROM daily_plans WHERE plan_date = ? ORDER BY id DESC LIMIT 1",
                (plan_date,),
            ).fetchone()
            if row is None:
                return None
            pid = int(row["id"])
        return self.get_plan_with_items(pid)

    def list_plans(self, limit: int = 25) -> List[Dict[str, Any]]:
        with self.db.connection() as conn:
            rows = conn.execute(
                """
                SELECT p.*, COUNT(i.id) AS item_count
                FROM daily_plans p
                LEFT JOIN daily_plan_items i ON i.plan_id = p.id
                GROUP BY p.id
                ORDER BY p.plan_date DESC, p.id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def update_item_status(self, item_id: int, status: str) -> bool:
        with self.db.connection() as conn:
            cur = conn.execute(
                "UPDATE daily_plan_items SET status = ?, updated_at = ? WHERE id = ?",
                (status, now_iso(), item_id),
            )
            return cur.rowcount > 0

    def delete_plan(self, plan_id: int) -> bool:
        with self.db.connection() as conn:
            cur = conn.execute("DELETE FROM daily_plans WHERE id = ?", (plan_id,))
            return cur.rowcount > 0

    def list_missed_plan_items(self, before_date: str) -> List[Dict[str, Any]]:
        with self.db.connection() as conn:
            rows = conn.execute(
                """
                SELECT i.*, p.plan_date, t.status AS current_task_status
                FROM daily_plan_items i
                JOIN daily_plans p ON p.id = i.plan_id
                LEFT JOIN tasks t ON t.id = i.task_id
                WHERE i.task_id IS NOT NULL
                  AND (
                        i.status = 'Missed'
                        OR (p.plan_date < ? AND i.status = 'Planned' AND t.status IN ('Pending', 'In Progress'))
                      )
                ORDER BY p.plan_date DESC, i.id DESC
                """,
                (before_date,),
            ).fetchall()
            return [dict(r) for r in rows]


class ActivityRepository:
    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def log(
        self,
        entity_type: str,
        entity_id: Optional[int],
        action: str,
        description: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> int:
        with self.db.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO activity_logs (entity_type, entity_id, action, description, metadata_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (entity_type, entity_id, action, description, json.dumps(metadata or {}), now_iso()),
            )
            return int(cur.lastrowid)

    def list_recent(
        self,
        limit: int = 100,
        entity_type: Optional[str] = None,
        action: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses: List[str] = []
        params: List[Any] = []
        if entity_type and entity_type != "All":
            clauses.append("entity_type = ?")
            params.append(entity_type)
        if action and action != "All":
            clauses.append("action = ?")
            params.append(action)
        if start_date:
            clauses.append("substr(created_at, 1, 10) >= ?")
            params.append(start_date[:10])
        if end_date:
            clauses.append("substr(created_at, 1, 10) <= ?")
            params.append(end_date[:10])
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)
        sql = f"SELECT * FROM activity_logs {where_sql} ORDER BY created_at DESC, id DESC LIMIT ?"
        with self.db.connection() as conn:
            rows = conn.execute(sql, params).fetchall()
            out: List[Dict[str, Any]] = []
            for r in rows:
                d = dict(r)
                try:
                    d["metadata"] = json.loads(d.get("metadata_json") or "{}")
                except json.JSONDecodeError:
                    d["metadata"] = {}
                out.append(d)
            return out


class ChatRepository:
    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def create_session(self, title: str) -> int:
        ts = now_iso()
        with self.db.connection() as conn:
            cur = conn.execute(
                "INSERT INTO chat_sessions (title, created_at, updated_at) VALUES (?, ?, ?)",
                (title.strip() or "New Conversation", ts, ts),
            )
            return int(cur.lastrowid)

    def get_session(self, session_id: int) -> Optional[Dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute(
                """
                SELECT s.*, COUNT(m.id) AS message_count
                FROM chat_sessions s
                LEFT JOIN chat_messages m ON m.session_id = s.id
                WHERE s.id = ?
                GROUP BY s.id
                """,
                (session_id,),
            ).fetchone()
            return _row_to_dict(row)

    def list_sessions(self, limit: int = 30) -> List[Dict[str, Any]]:
        with self.db.connection() as conn:
            rows = conn.execute(
                """
                SELECT s.*, COUNT(m.id) AS message_count
                FROM chat_sessions s
                LEFT JOIN chat_messages m ON m.session_id = s.id
                GROUP BY s.id
                ORDER BY s.updated_at DESC, s.id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def delete_session(self, session_id: int) -> bool:
        with self.db.connection() as conn:
            cur = conn.execute("DELETE FROM chat_sessions WHERE id = ?", (session_id,))
            return cur.rowcount > 0

    def add_message(
        self, session_id: int, role: str, content: str, context_summary: str = "", model_used: str = ""
    ) -> int:
        ts = now_iso()
        with self.db.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO chat_messages (session_id, role, content, context_summary, model_used, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (session_id, role, content, context_summary, model_used, ts),
            )
            conn.execute("UPDATE chat_sessions SET updated_at = ? WHERE id = ?", (ts, session_id))
            return int(cur.lastrowid)

    def list_messages(self, session_id: int, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        with self.db.connection() as conn:
            if limit is not None and limit > 0:
                rows = conn.execute(
                    """
                    SELECT * FROM (
                        SELECT * FROM chat_messages WHERE session_id = ? ORDER BY id DESC LIMIT ?
                    ) sub ORDER BY id ASC
                    """,
                    (session_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM chat_messages WHERE session_id = ? ORDER BY id ASC",
                    (session_id,),
                ).fetchall()
            return [dict(r) for r in rows]
