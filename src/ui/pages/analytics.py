"""Productivity Analytics page — real charts computed from SQLite."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from src.container import ServiceContainer
from src.exceptions import LifeOSError
from src.ui.components import (
    render_empty_state,
    render_metric_card,
    render_page_header,
    show_error_banner,
)


def render(services: ServiceContainer) -> None:
    render_page_header(
        "Productivity Analytics",
        "Trends, completion rates, backlog health, and goal progress calculated from SQLite.",
        badge_text="Analytics",
    )

    c_opt1, c_opt2 = st.columns(2)
    with c_opt1:
        days = st.selectbox("Daily Trend Window", [7, 14, 30], index=1, format_func=lambda d: f"Last {d} days")
    with c_opt2:
        weeks = st.selectbox("Weekly Trend Window", [4, 6, 8, 12], index=1, format_func=lambda w: f"Last {w} weeks")

    try:
        snap = services.analytics.get_snapshot(days=int(days), weeks=int(weeks))
    except LifeOSError as exc:
        show_error_banner(str(exc))
        return

    # KPI Row
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_metric_card("Completion Rate", f"{snap.completion_rate_pct:.1f}%", "Excluding cancelled", "#059669")
    with k2:
        render_metric_card("Completed Tasks", snap.completed_tasks, f"of {snap.total_tasks} total", "#4F46E5")
    with k3:
        render_metric_card("Active Backlog", snap.pending_tasks + snap.in_progress_tasks, "Pending + In Progress", "#D97706")
    with k4:
        render_metric_card("Overdue Tasks", snap.overdue_tasks, "Past deadline & open", "#DC2626")

    if snap.total_tasks == 0 and not snap.goal_progress_list:
        render_empty_state(
            "📈",
            "No data to analyze yet",
            "Create tasks and goals to unlock real-time productivity analytics.",
        )
        return

    # Daily & Weekly Trends
    col_l, col_r = st.columns(2)
    with col_l:
        st.subheader("Daily Completion vs Created")
        daily_df = pd.DataFrame(snap.daily_completion_trend)
        if not daily_df.empty:
            melted = daily_df.melt(
                id_vars=["date"], value_vars=["created", "completed"], var_name="Type", value_name="Count"
            )
            chart = (
                alt.Chart(melted)
                .mark_line(point=True)
                .encode(
                    x=alt.X("date:T", title="Date"),
                    y=alt.Y("Count:Q", title="Tasks"),
                    color=alt.Color(
                        "Type:N",
                        scale=alt.Scale(domain=["created", "completed"], range=["#64748B", "#059669"]),
                        legend=alt.Legend(orient="top"),
                    ),
                    tooltip=["date:T", "Type", "Count"],
                )
                .properties(height=270)
            )
            st.altair_chart(chart, use_container_width=True)

    with col_r:
        st.subheader("Weekly Completion Trend")
        weekly_df = pd.DataFrame(snap.weekly_completion_trend)
        if not weekly_df.empty:
            w_melted = weekly_df.melt(
                id_vars=["week"], value_vars=["created", "completed"], var_name="Type", value_name="Count"
            )
            chart = (
                alt.Chart(w_melted)
                .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
                .encode(
                    x=alt.X("week:N", sort=None, title="Week Starting"),
                    y=alt.Y("Count:Q", title="Tasks"),
                    color=alt.Color(
                        "Type:N",
                        scale=alt.Scale(domain=["created", "completed"], range=["#94A3B8", "#4F46E5"]),
                        legend=alt.Legend(orient="top"),
                    ),
                    xOffset="Type:N",
                    tooltip=["week", "Type", "Count"],
                )
                .properties(height=270)
            )
            st.altair_chart(chart, use_container_width=True)

    # Pending Backlog & Overdue / Priority
    col_b1, col_b2, col_b3 = st.columns(3)
    with col_b1:
        st.subheader("Open Task Backlog Trend")
        pend_df = pd.DataFrame(snap.pending_trend)
        if not pend_df.empty:
            area = (
                alt.Chart(pend_df)
                .mark_area(line={"color": "#D97706"}, color="rgba(217, 119, 6, 0.2)")
                .encode(
                    x=alt.X("date:T", title="Date"),
                    y=alt.Y("open_tasks:Q", title="Open Tasks"),
                    tooltip=["date:T", "open_tasks"],
                )
                .properties(height=240)
            )
            st.altair_chart(area, use_container_width=True)

    with col_b2:
        st.subheader("Priority Distribution")
        prio_df = pd.DataFrame(
            [{"Priority": k, "Count": v} for k, v in snap.priority_distribution.items()]
        )
        bar = (
            alt.Chart(prio_df)
            .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
            .encode(
                x=alt.X("Priority:N", sort=["High", "Medium", "Low"], title=None),
                y=alt.Y("Count:Q", title="Tasks"),
                color=alt.Color(
                    "Priority:N",
                    scale=alt.Scale(domain=["High", "Medium", "Low"], range=["#DC2626", "#D97706", "#059669"]),
                    legend=None,
                ),
                tooltip=["Priority", "Count"],
            )
            .properties(height=240)
        )
        st.altair_chart(bar, use_container_width=True)

    with col_b3:
        st.subheader("Overdue by Priority")
        od_df = pd.DataFrame(
            [{"Priority": k, "Overdue": v} for k, v in snap.overdue_by_priority.items()]
        )
        if od_df["Overdue"].sum() > 0:
            od_bar = (
                alt.Chart(od_df)
                .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
                .encode(
                    x=alt.X("Priority:N", sort=["High", "Medium", "Low"], title=None),
                    y=alt.Y("Overdue:Q", title="Overdue Tasks"),
                    color=alt.Color(
                        "Priority:N",
                        scale=alt.Scale(domain=["High", "Medium", "Low"], range=["#B91C1C", "#EA580C", "#CA8A04"]),
                        legend=None,
                    ),
                    tooltip=["Priority", "Overdue"],
                )
                .properties(height=240)
            )
            st.altair_chart(od_bar, use_container_width=True)
        else:
            render_empty_state("🎉", "No overdue tasks", "Every active task is currently within its deadline.")

    # Goal Progress Overview
    st.subheader("Goal Progress Overview")
    if snap.goal_progress_list:
        gdf = pd.DataFrame(snap.goal_progress_list)
        g_chart = (
            alt.Chart(gdf)
            .mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4)
            .encode(
                y=alt.Y("title:N", sort="-x", title=None),
                x=alt.X("progress:Q", scale=alt.Scale(domain=[0, 100]), title="Progress (%)"),
                color=alt.Color("status:N", legend=alt.Legend(orient="top")),
                tooltip=["title", "progress", "status", "target_date", "completed_tasks", "linked_tasks"],
            )
            .properties(height=max(160, len(gdf) * 38))
        )
        st.altair_chart(g_chart, use_container_width=True)
        st.dataframe(
            gdf.rename(
                columns={
                    "title": "Goal",
                    "progress": "Progress (%)",
                    "status": "Status",
                    "target_date": "Target Date",
                    "linked_tasks": "Linked Tasks",
                    "completed_tasks": "Completed Tasks",
                }
            )[["Goal", "Progress (%)", "Status", "Target Date", "Completed Tasks", "Linked Tasks"]],
            use_container_width=True,
            hide_index=True,
        )
    else:
        render_empty_state("🎯", "No goals created yet", "Add goals in 'My Goals' to track progress charts here.")
