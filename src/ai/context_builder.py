"""Bounded, relevant SQLite context builder for the LifeOS AI Assistant."""

from __future__ import annotations

from datetime import date, timedelta
from typing import List, Optional, Tuple

from config import AppConfig, CONFIG
from src.schemas.task import TaskStatus
from src.services.activity_service import ActivityService
from src.services.analytics_service import AnalyticsService
from src.services.dashboard_service import DashboardService
from src.services.goal_service import GoalService
from src.services.missed_task_service import MissedTaskService
from src.services.planner_service import PlannerService
from src.services.prioritization_service import PrioritizationService
from src.services.task_service import TaskService


def _truncate(text: str, max_chars: int) -> str:
    clean = " ".join(text.split())
    if len(clean) <= max_chars:
        return clean
    return clean[: max_chars - 3].rstrip() + "..."


class ContextBuilder:
    """Retrieves compact, query-relevant productivity context from SQLite.

    Enforces configurable record count, description length, and total character
    budgets so the entire database is never dumped into the LLM prompt.
    """

    def __init__(
        self,
        task_service: TaskService,
        goal_service: GoalService,
        prioritization_service: PrioritizationService,
        missed_task_service: MissedTaskService,
        planner_service: PlannerService,
        dashboard_service: DashboardService,
        analytics_service: AnalyticsService,
        activity_service: ActivityService,
        config: Optional[AppConfig] = None,
    ) -> None:
        self.task_service = task_service
        self.goal_service = goal_service
        self.prioritization_service = prioritization_service
        self.missed_task_service = missed_task_service
        self.planner_service = planner_service
        self.dashboard_service = dashboard_service
        self.analytics_service = analytics_service
        self.activity_service = activity_service
        self.config = config or CONFIG

    def build_context(
        self,
        user_query: str,
        reference_date: Optional[date] = None,
    ) -> Tuple[str, str]:
        """Return `(context_text, short_summary)` tailored to `user_query`."""
        today = reference_date or date.today()
        tomorrow = today + timedelta(days=1)
        q = user_query.lower()

        metrics = self.dashboard_service.get_metrics(reference_date=today)
        all_tasks = self.task_service.list_tasks(reference_date=today)
        prioritized = self.prioritization_service.prioritize_tasks(all_tasks, reference_date=today)
        goals = self.goal_service.list_goals()

        sections: List[str] = []
        summary_parts: List[str] = []

        # 1. Always include factual, app-computed metrics
        sections.append(
            "SUMMARY METRICS (computed from SQLite):\n"
            f"- Reference Date: {today.isoformat()}\n"
            f"- Total Tasks: {metrics.total_tasks}\n"
            f"- Completed Tasks: {metrics.completed_tasks}\n"
            f"- Pending Tasks: {metrics.pending_tasks}\n"
            f"- In Progress Tasks: {metrics.in_progress_tasks}\n"
            f"- Cancelled Tasks: {metrics.cancelled_tasks}\n"
            f"- Overdue Tasks: {metrics.overdue_tasks}\n"
            f"- Completed Today: {metrics.completed_today}\n"
            f"- Daily Productivity: {metrics.daily_productivity_pct}%\n"
            f"- Active Goals: {metrics.active_goals} (Completed Goals: {metrics.completed_goals}, "
            f"Average Goal Progress: {metrics.goal_completion_pct}%)"
        )

        # 2. Select relevant tasks (never dump entire database)
        wants_overdue = any(w in q for w in ("overdue", "missed", "late", "behind", "delayed"))
        wants_plan = any(w in q for w in ("plan", "schedule", "tomorrow", "today", "first", "order"))
        wants_goals = any(w in q for w in ("goal", "target", "milestone", "objective"))
        wants_analytics = any(
            w in q for w in ("week", "month", "trend", "analytics", "progress", "productivity", "summary")
        )
        wants_activity = any(w in q for w in ("activity", "history", "recent", "log", "did i"))

        max_tasks = self.config.ai_max_context_tasks
        desc_limit = self.config.ai_max_description_chars
        task_map = {t.id: t for t in all_tasks}

        if wants_overdue:
            missed_items = self.missed_task_service.detect_missed_tasks(reference_date=today)[:max_tasks]
            if missed_items:
                lines = ["OVERDUE / MISSED TASKS:"]
                for m in missed_items:
                    reason_text = _truncate(" | ".join(m.recorded_reasons), desc_limit)
                    lines.append(
                        f"- [#{m.task_id}] {m.title} | Priority: {m.priority.value} | "
                        f"Status: {m.status.value} | Due: {m.deadline or 'None'} | "
                        f"Days Overdue: {m.days_overdue} | Reasons: {reason_text}"
                    )
                sections.append("\n".join(lines))
                summary_parts.append(f"{len(missed_items)} missed/overdue tasks")
            else:
                sections.append("OVERDUE / MISSED TASKS:\n- None recorded.")
                summary_parts.append("0 overdue tasks")

        selected_priorities = prioritized[:max_tasks]
        if selected_priorities:
            lines = [f"TOP PRIORITIZED ACTIVE TASKS (showing {len(selected_priorities)} of {len(prioritized)} active):"]
            for p in selected_priorities:
                raw_task = task_map.get(p.task_id)
                desc = _truncate(raw_task.description, desc_limit) if raw_task and raw_task.description else ""
                line = (
                    f"- [#{p.task_id}] {p.title} | Score: {p.score} ({p.category}) | "
                    f"Priority: {p.priority.value} | Status: {p.status.value} | "
                    f"Due: {p.deadline or 'None'} | Est: {p.estimated_duration_minutes}m"
                )
                if p.goal_title:
                    line += f" | Goal: {p.goal_title}"
                if desc:
                    line += f" | Notes: {desc}"
                lines.append(line)
            sections.append("\n".join(lines))
            summary_parts.append(f"{len(selected_priorities)} prioritized tasks")
        else:
            sections.append("ACTIVE TASKS:\n- No active Pending or In Progress tasks found.")

        # 3. Goals context
        max_goals = self.config.ai_max_context_goals
        relevant_goals = [g for g in goals if wants_goals or g.status.value == "Active"][:max_goals]
        if relevant_goals:
            lines = [f"GOALS (showing {len(relevant_goals)} of {len(goals)}):"]
            for g in relevant_goals:
                g_desc = _truncate(g.description, desc_limit) if g.description else ""
                line = (
                    f"- [#{g.id}] {g.title} | Status: {g.status.value} | Progress: {g.progress}% | "
                    f"Target: {g.target_date or 'None'} | Tasks: {g.completed_task_count}/{g.linked_task_count} done"
                )
                if g_desc:
                    line += f" | Notes: {g_desc}"
                lines.append(line)
            sections.append("\n".join(lines))
            summary_parts.append(f"{len(relevant_goals)} goals")

        # 4. Schedule / Daily Plan context when relevant
        if wants_plan:
            target_date_str = tomorrow.isoformat() if "tomorrow" in q else today.isoformat()
            latest_plan = self.planner_service.get_latest_plan_for_date(target_date_str)
            if latest_plan:
                lines = [
                    f"SAVED DAILY PLAN FOR {latest_plan.plan_date} "
                    f"({latest_plan.total_planned_minutes}/{latest_plan.available_minutes}m):"
                ]
                for item in latest_plan.items[:max_tasks]:
                    lines.append(
                        f"- {item.suggested_start}-{item.suggested_end} | {item.task_title} "
                        f"({item.duration_minutes}m, {item.priority.value}, {item.status})"
                    )
                sections.append("\n".join(lines))
                summary_parts.append(f"plan for {latest_plan.plan_date}")
            else:
                sections.append(f"SAVED DAILY PLAN FOR {target_date_str}:\n- No saved plan exists yet.")

        # 5. Weekly / monthly analytics summary
        if wants_analytics:
            snapshot = self.analytics_service.get_snapshot(days=30, weeks=4, reference_date=today)
            last_7 = snapshot.daily_completion_trend[-7:]
            completed_7 = sum(int(d["completed"]) for d in last_7)
            created_7 = sum(int(d["created"]) for d in last_7)
            completed_30 = sum(int(d["completed"]) for d in snapshot.daily_completion_trend)
            created_30 = sum(int(d["created"]) for d in snapshot.daily_completion_trend)
            sections.append(
                "PRODUCTIVITY ANALYTICS (computed from SQLite):\n"
                f"- Overall Completion Rate (excluding cancelled): {snapshot.completion_rate_pct}%\n"
                f"- Last 7 Days: {completed_7} task(s) completed, {created_7} task(s) created\n"
                f"- Last 30 Days: {completed_30} task(s) completed, {created_30} task(s) created\n"
                f"- Priority Breakdown: {snapshot.priority_distribution}\n"
                f"- Status Breakdown: {snapshot.status_distribution}"
            )
            summary_parts.append("7d/30d analytics")

        # 6. Recent activity logs when relevant
        if wants_activity:
            recent_acts = self.activity_service.get_recent(limit=self.config.ai_max_context_activities)
            if recent_acts:
                lines = ["RECENT ACTIVITY:"]
                for a in recent_acts:
                    lines.append(f"- {a['created_at']}: {_truncate(str(a['description']), desc_limit)}")
                sections.append("\n".join(lines))
                summary_parts.append(f"{len(recent_acts)} recent activities")

        full_text = "\n\n".join(sections)
        if len(full_text) > self.config.ai_max_context_chars:
            full_text = full_text[: self.config.ai_max_context_chars - 35].rstrip() + "\n\n[Context truncated to limit]"

        summary = ", ".join(summary_parts) if summary_parts else "metrics & active records"
        return full_text, summary
