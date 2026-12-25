"""Dashboard page — live KPIs, alerts, schedules, and charts from SQLite."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from src.container import ServiceContainer
from src.exceptions import LifeOSError
from src.ui.components import (
    badge_html,
    priority_badge_html,
    render_empty_state,
    render_metric_card,
    render_page_header,
    show_error_banner,
    status_badge_html,
)


def render(services: ServiceContainer) -> None:
    render_page_header(
        "Dashboard",
        "Your live personal productivity overview powered directly by SQLite.",
        badge_text="Live Data",
    )

    try:
        data = services.dashboard.get_dashboard_data()
    except LifeOSError as exc:
        show_error_banner(str(exc))
        return

    metrics = data["metrics"]
    analytics = data["analytics"]

    # Row 1: Primary Task KPIs
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_metric_card("Total Tasks", metrics.total_tasks, f"{metrics.cancelled_tasks} cancelled", "#4F46E5")
    with c2:
        render_metric_card("Completed Tasks", metrics.completed_tasks, f"{metrics.completed_today} completed today", "#059669")
    with c3:
        render_metric_card("Pending Tasks", metrics.pending_tasks, "Waiting to start", "#D97706")
    with c4:
        render_metric_card("In Progress", metrics.in_progress_tasks, "Currently active", "#2563EB")

    # Row 2: Overdue & Goal KPIs
    c5, c6, c7, c8 = st.columns(4)
    with c5:
        render_metric_card("Overdue Tasks", metrics.overdue_tasks, "Needs attention", "#DC2626")
    with c6:
        render_metric_card("Active Goals", metrics.active_goals, f"{metrics.completed_goals} completed", "#7C3AED")
    with c7:
        render_metric_card("Goal Completion", f"{metrics.goal_completion_pct:.1f}%", "Average progress", "#0891B2")
    with c8:
        sub = (
            f"{metrics.completed_today}/{metrics.due_today_total} due today done"
            if metrics.due_today_total > 0
            else "Overall active ratio"
        )
        render_metric_card("Daily Productivity", f"{metrics.daily_productivity_pct:.1f}%", sub, "#0D9488")

    # Overdue Alerts
    overdue_alerts = data["overdue_alerts"]
    if overdue_alerts:
        st.error(
            f"**{len(overdue_alerts)} overdue task(s) detected.** "
            "Review them in **My Tasks** or **Daily Planner → Missed Tasks**.",
            icon="🚨",
        )
        with st.expander("View Overdue Task Alerts", expanded=True):
            for task in overdue_alerts[:6]:
                st.markdown(
                    f"- **{task.title}** {priority_badge_html(task.priority.value)} "
                    f"{status_badge_html(task.status.value)} — Due `{task.deadline}` ({task.estimated_duration_minutes}m)",
                    unsafe_allow_html=True,
                )

    st.markdown("")

    # Charts Row
    chart_col1, chart_col2, chart_col3 = st.columns([1.6, 1, 1])

    with chart_col1:
        st.subheader("Weekly Productivity")
        weekly_df = pd.DataFrame(analytics.weekly_completion_trend)
        if not weekly_df.empty and (weekly_df["completed"].sum() > 0 or weekly_df["created"].sum() > 0):
            melted = weekly_df.melt(
                id_vars=["week"],
                value_vars=["created", "completed"],
                var_name="Metric",
                value_name="Tasks",
            )
            chart = (
                alt.Chart(melted)
                .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
                .encode(
                    x=alt.X("week:N", title="Week Starting", sort=None),
                    y=alt.Y("Tasks:Q", title="Task Count"),
                    color=alt.Color(
                        "Metric:N",
                        scale=alt.Scale(domain=["created", "completed"], range=["#94A3B8", "#4F46E5"]),
                        legend=alt.Legend(orient="top"),
                    ),
                    xOffset="Metric:N",
                    tooltip=["week", "Metric", "Tasks"],
                )
                .properties(height=250)
            )
            st.altair_chart(chart, use_container_width=True)
        else:
            render_empty_state("📊", "No weekly trend yet", "Create and complete tasks to populate this chart.")

    with chart_col2:
        st.subheader("Task Status")
        status_df = pd.DataFrame(
            [{"Status": k, "Count": v} for k, v in analytics.status_distribution.items() if v > 0]
        )
        if not status_df.empty:
            donut = (
                alt.Chart(status_df)
                .mark_arc(innerRadius=48, outerRadius=82)
                .encode(
                    theta=alt.Theta("Count:Q"),
                    color=alt.Color(
                        "Status:N",
                        scale=alt.Scale(
                            domain=["Pending", "In Progress", "Completed", "Cancelled"],
                            range=["#D97706", "#2563EB", "#059669", "#94A3B8"],
                        ),
                        legend=alt.Legend(orient="bottom"),
                    ),
                    tooltip=["Status", "Count"],
                )
                .properties(height=250)
            )
            st.altair_chart(donut, use_container_width=True)
        else:
            render_empty_state("🗂️", "No tasks yet", "Add tasks to see status distribution.")

    with chart_col3:
        st.subheader("Priority Mix")
        prio_df = pd.DataFrame(
            [{"Priority": k, "Count": v} for k, v in analytics.priority_distribution.items()]
        )
        if prio_df["Count"].sum() > 0:
            bar = (
                alt.Chart(prio_df)
                .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
                .encode(
                    x=alt.X("Priority:N", sort=["High", "Medium", "Low"], title=None),
                    y=alt.Y("Count:Q", title="Tasks"),
                    color=alt.Color(
                        "Priority:N",
                        scale=alt.Scale(
                            domain=["High", "Medium", "Low"],
                            range=["#DC2626", "#D97706", "#059669"],
                        ),
                        legend=None,
                    ),
                    tooltip=["Priority", "Count"],
                )
                .properties(height=250)
            )
            st.altair_chart(bar, use_container_width=True)
        else:
            render_empty_state("🎯", "No priorities yet", "Add tasks to see priority distribution.")

    st.markdown("")

    # Bottom Panels: Today's Tasks, Upcoming Deadlines, Smart Priorities & Activity
    left, right = st.columns([1.25, 1])

    with left:
        st.subheader("Today's Tasks & Active Focus")
        todays_tasks = data["todays_tasks"]
        if todays_tasks:
            for t in todays_tasks:
                due_lbl = f"Due `{t.deadline}`" if t.deadline else "No deadline"
                goal_lbl = f" • Goal: *{t.goal_title}*" if t.goal_title else ""
                st.markdown(
                    f"**{t.title}** {priority_badge_html(t.priority.value)} {status_badge_html(t.status.value)}  \n"
                    f"<small>{due_lbl} • {t.estimated_duration_minutes}m{goal_lbl}</small>",
                    unsafe_allow_html=True,
                )
                st.divider()
        else:
            render_empty_state("✨", "Clear for today!", "No active tasks are due today or currently in progress.")

        st.subheader("Upcoming Deadlines (Next 7 Days)")
        upcoming = data["upcoming_deadlines"]
        if upcoming:
            for t in upcoming[:6]:
                st.markdown(
                    f"- **{t.title}** {priority_badge_html(t.priority.value)} — Due `{t.deadline}` ({t.estimated_duration_minutes}m)",
                    unsafe_allow_html=True,
                )
        else:
            render_empty_state("📅", "No upcoming deadlines", "Tasks due in the next 7 days will appear here.")

    with right:
        st.subheader("Top Recommended Priorities")
        top_priorities = data["top_priorities"]
        if top_priorities:
            for p in top_priorities:
                st.markdown(
                    f"**{p.title}** {badge_html(f'Score {p.score}', 'info')} "
                    f"{priority_badge_html(p.category)}  \n"
                    f"<small>{p.reason}</small>",
                    unsafe_allow_html=True,
                )
                st.divider()
        else:
            render_empty_state("🧠", "Nothing to prioritize", "Create pending tasks to see smart priority rankings.")

        st.subheader("Recent Activity")
        recent_activity = data["recent_activity"]
        if recent_activity:
            for act in recent_activity:
                ts = str(act["created_at"]).replace("T", " ")
                st.markdown(f"- `{ts}` — {act['description']}")
        else:
            render_empty_state("🕒", "No activity recorded", "Actions on tasks, goals, and plans appear here.")
