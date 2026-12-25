"""Activity History page — chronological audit log and field-level task history."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.container import ServiceContainer
from src.ui.components import render_empty_state, render_page_header


def render(services: ServiceContainer) -> None:
    render_page_header(
        "Activity History",
        "Chronological record of tasks, goals, daily plans, and AI assistant queries.",
        badge_text="Audit Log",
    )

    tab_logs, tab_task_hist = st.tabs(["🕒 Application Activity", "🔄 Task Change & Reschedule History"])

    with tab_logs:
        f1, f2, f3 = st.columns([1.2, 1.4, 1])
        with f1:
            entity_filter = st.selectbox(
                "Entity Type", ["All", "task", "goal", "daily_plan", "assistant"]
            )
        with f2:
            action_filter = st.selectbox(
                "Action",
                [
                    "All",
                    "task_created",
                    "task_updated",
                    "task_completed",
                    "task_rescheduled",
                    "task_deleted",
                    "goal_created",
                    "goal_updated",
                    "goal_progress_updated",
                    "goal_completed",
                    "goal_deleted",
                    "daily_plan_generated",
                    "plan_item_status_updated",
                    "daily_plan_deleted",
                    "assistant_query",
                ],
            )
        with f3:
            limit = st.selectbox("Max Records", [25, 50, 100, 250], index=1)

        logs = services.activity.get_recent(
            limit=int(limit),
            entity_type=entity_filter,
            action=action_filter,
        )
        if not logs:
            render_empty_state(
                "🕒",
                "No activity entries match your filters",
                "Operations you perform across LifeOS are automatically logged here.",
            )
        else:
            df = pd.DataFrame(
                [
                    {
                        "Timestamp": str(r["created_at"]).replace("T", " "),
                        "Entity": r["entity_type"],
                        "Entity ID": r["entity_id"] if r["entity_id"] is not None else "—",
                        "Action": r["action"],
                        "Description": r["description"],
                    }
                    for r in logs
                ]
            )
            st.dataframe(df, use_container_width=True, hide_index=True)

    with tab_task_hist:
        st.caption(
            "Tracks field-level changes, deadline reschedules, status transitions, and deletions."
        )
        history = services.tasks.get_task_history(limit=150)
        if not history:
            render_empty_state(
                "🔄",
                "No task history yet",
                "Task creations, edits, status transitions, and reschedules will appear here.",
            )
        else:
            hdf = pd.DataFrame(
                [
                    {
                        "Timestamp": str(h["changed_at"]).replace("T", " "),
                        "Task": h["task_title"] or f"Task #{h['task_id']}",
                        "Field": h["field_name"],
                        "Old Value": h["old_value"] if h["old_value"] is not None else "—",
                        "New Value": h["new_value"] if h["new_value"] is not None else "—",
                        "Reason": h["change_reason"] or "—",
                    }
                    for h in history
                ]
            )
            st.dataframe(hdf, use_container_width=True, hide_index=True)
