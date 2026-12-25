"""My Goals page — create, track, edit, delete goals and inspect linked tasks."""

from __future__ import annotations

from datetime import date

import streamlit as st
from pydantic import ValidationError as PydanticValidationError

from src.container import ServiceContainer
from src.exceptions import LifeOSError
from src.schemas.goal import GoalCreate, GoalStatus, GoalUpdate
from src.ui.components import (
    format_validation_error,
    render_empty_state,
    render_page_header,
    show_error_banner,
    show_success_banner,
    status_badge_html,
)


def render(services: ServiceContainer) -> None:
    render_page_header(
        "My Goals",
        "Define personal goals, track progress (0–100%), and connect actionable tasks.",
        badge_text="Goal Tracking",
    )

    tab_view, tab_add = st.tabs(["🎯 Your Goals", "➕ Create Goal"])

    with tab_add:
        st.subheader("Create a New Goal")
        with st.form("create_goal_form", clear_on_submit=True):
            c1, c2 = st.columns([2, 1])
            with c1:
                title = st.text_input("Goal Title *", max_chars=150, placeholder="e.g., Complete Python Certification")
                description = st.text_area(
                    "Description",
                    max_chars=1500,
                    height=100,
                    placeholder="What does achieving this goal look like?",
                )
            with c2:
                use_target = st.checkbox("Set target date", value=True)
                target_date = st.date_input("Target Date", value=date.today(), disabled=not use_target)
                progress = st.slider("Initial Progress (%)", 0, 100, 0)
                status = st.selectbox("Status", [s.value for s in GoalStatus], index=0)

            if st.form_submit_button("Create Goal", type="primary"):
                try:
                    payload = GoalCreate(
                        title=title,
                        description=description,
                        target_date=target_date.isoformat() if use_target else None,
                        progress=int(progress),
                        status=GoalStatus(status),
                    )
                    created = services.goals.create_goal(payload)
                    show_success_banner(f"Goal '{created.title}' created (#{created.id}).")
                    st.rerun()
                except PydanticValidationError as exc:
                    show_error_banner(format_validation_error(exc))
                except LifeOSError as exc:
                    show_error_banner(str(exc))

    with tab_view:
        fc1, fc2 = st.columns([2, 1])
        with fc1:
            search = st.text_input("Search goals", placeholder="Search title or description...")
        with fc2:
            status_filter = st.selectbox("Status", ["All"] + [s.value for s in GoalStatus], key="goal_status_filter")

        goals = services.goals.list_goals(status=status_filter, search=search)
        if not goals:
            render_empty_state(
                "🎯",
                "No goals found",
                "Create a personal goal to start tracking milestones and linking tasks.",
            )
            return

        all_tasks = services.tasks.list_tasks()
        tasks_by_goal: dict[int, list] = {}
        for t in all_tasks:
            if t.goal_id is not None:
                tasks_by_goal.setdefault(t.goal_id, []).append(t)

        for goal in goals:
            with st.container(border=True):
                h1, h2 = st.columns([3, 1])
                with h1:
                    st.markdown(
                        f"### {goal.title} {status_badge_html(goal.status.value)}",
                        unsafe_allow_html=True,
                    )
                    if goal.description:
                        st.write(goal.description)
                    st.caption(
                        f"Target date: `{goal.target_date or 'Not set'}` • "
                        f"Linked tasks: **{goal.completed_task_count}/{goal.linked_task_count}** completed"
                    )
                with h2:
                    st.metric("Progress", f"{goal.progress}%")

                st.progress(goal.progress / 100.0)

                linked = tasks_by_goal.get(goal.id, [])
                if linked:
                    with st.expander(f"Linked Tasks ({len(linked)})"):
                        for t in linked:
                            st.markdown(
                                f"- **{t.title}** {status_badge_html(t.status.value)} "
                                f"(Due `{t.deadline or 'None'}`, {t.estimated_duration_minutes}m)",
                                unsafe_allow_html=True,
                            )

                with st.expander(f"Edit or Delete Goal #{goal.id}"):
                    with st.form(f"edit_goal_{goal.id}"):
                        ec1, ec2 = st.columns([2, 1])
                        with ec1:
                            e_title = st.text_input("Title", value=goal.title, key=f"eg_title_{goal.id}")
                            e_desc = st.text_area("Description", value=goal.description, key=f"eg_desc_{goal.id}")
                        with ec2:
                            e_has_target = st.checkbox(
                                "Has target date",
                                value=goal.target_date is not None,
                                key=f"eg_has_target_{goal.id}",
                            )
                            default_dt = date.fromisoformat(goal.target_date) if goal.target_date else date.today()
                            e_target = st.date_input(
                                "Target Date",
                                value=default_dt,
                                disabled=not e_has_target,
                                key=f"eg_target_{goal.id}",
                            )
                            e_progress = st.slider(
                                "Progress (%)", 0, 100, goal.progress, key=f"eg_prog_{goal.id}"
                            )
                            e_status = st.selectbox(
                                "Status",
                                [s.value for s in GoalStatus],
                                index=[s.value for s in GoalStatus].index(goal.status.value),
                                key=f"eg_status_{goal.id}",
                            )

                        if st.form_submit_button("Update Goal", type="primary"):
                            try:
                                upd = GoalUpdate(
                                    title=e_title,
                                    description=e_desc,
                                    target_date=e_target.isoformat() if e_has_target else None,
                                    clear_target_date=not e_has_target,
                                    progress=int(e_progress),
                                    status=GoalStatus(e_status),
                                )
                                services.goals.update_goal(goal.id, upd)
                                show_success_banner("Goal updated successfully.")
                                st.rerun()
                            except PydanticValidationError as exc:
                                show_error_banner(format_validation_error(exc))
                            except LifeOSError as exc:
                                show_error_banner(str(exc))

                    dc1, dc2 = st.columns([2, 1])
                    with dc1:
                        confirm_del = st.checkbox(
                            f"Confirm deleting '{goal.title}' (linked tasks will be kept unlinked)",
                            key=f"confirm_del_goal_{goal.id}",
                        )
                    with dc2:
                        if st.button(
                            "🗑 Delete Goal",
                            key=f"del_goal_{goal.id}",
                            disabled=not confirm_del,
                            use_container_width=True,
                        ):
                            services.goals.delete_goal(goal.id)
                            show_success_banner("Goal deleted.")
                            st.rerun()
