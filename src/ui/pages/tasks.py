"""My Tasks page — full CRUD, search/filter, overdue detection, and smart priority scores."""

from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st
from pydantic import ValidationError as PydanticValidationError

from src.container import ServiceContainer
from src.exceptions import LifeOSError
from src.schemas.task import TaskCreate, TaskPriority, TaskStatus, TaskUpdate
from src.ui.components import (
    badge_html,
    format_validation_error,
    priority_badge_html,
    render_empty_state,
    render_page_header,
    show_error_banner,
    show_success_banner,
    status_badge_html,
)


def render(services: ServiceContainer) -> None:
    render_page_header(
        "My Tasks",
        "Create, organize, filter, edit, delete, and prioritize your personal tasks.",
        badge_text="CRUD + Smart Ranking",
    )

    goals = services.goals.list_goals()
    goal_options = {f"{g.title} ({g.status.value})": g.id for g in goals}
    goal_choices = ["None"] + list(goal_options.keys())

    tab_manage, tab_add, tab_priority = st.tabs(
        ["📋 Manage Tasks", "➕ Add New Task", "🧠 Smart Prioritization"]
    )

    # --- TAB 1: ADD TASK ---
    with tab_add:
        st.subheader("Create a New Task")
        with st.form("create_task_form", clear_on_submit=True):
            col1, col2 = st.columns([2, 1])
            with col1:
                title = st.text_input("Task Title *", max_chars=150, placeholder="e.g., Prepare quarterly review deck")
                description = st.text_area(
                    "Description",
                    max_chars=1500,
                    height=100,
                    placeholder="Optional notes, checklist, or links...",
                )
            with col2:
                priority = st.selectbox("Priority", [p.value for p in TaskPriority], index=1)
                status = st.selectbox("Initial Status", [s.value for s in TaskStatus], index=0)
                use_deadline = st.checkbox("Set deadline", value=True)
                deadline_val = st.date_input("Deadline", value=date.today(), disabled=not use_deadline)
                duration = st.number_input(
                    "Estimated Duration (minutes)", min_value=5, max_value=1440, value=30, step=5
                )
                selected_goal_label = st.selectbox("Link to Goal (optional)", goal_choices)

            submitted = st.form_submit_button("Create Task", type="primary")
            if submitted:
                try:
                    payload = TaskCreate(
                        title=title,
                        description=description,
                        priority=TaskPriority(priority),
                        status=TaskStatus(status),
                        deadline=deadline_val.isoformat() if use_deadline else None,
                        estimated_duration_minutes=int(duration),
                        goal_id=goal_options.get(selected_goal_label) if selected_goal_label != "None" else None,
                    )
                    created = services.tasks.create_task(payload)
                    show_success_banner(f"Task '{created.title}' created (#{created.id}).")
                    st.rerun()
                except PydanticValidationError as exc:
                    show_error_banner(f"Please fix the following validation errors:\n{format_validation_error(exc)}")
                except LifeOSError as exc:
                    show_error_banner(str(exc))

    # --- TAB 2: MANAGE TASKS ---
    with tab_manage:
        f1, f2, f3, f4, f5 = st.columns([2, 1, 1, 1.2, 0.9])
        with f1:
            search_query = st.text_input("Search", placeholder="Title, description, or goal...")
        with f2:
            status_filter = st.selectbox("Status", ["All"] + [s.value for s in TaskStatus], key="task_status_filter")
        with f3:
            prio_filter = st.selectbox("Priority", ["All"] + [p.value for p in TaskPriority], key="task_prio_filter")
        with f4:
            goal_filter_label = st.selectbox("Goal Filter", ["All Goals"] + list(goal_options.keys()))
        with f5:
            overdue_only = st.checkbox("Overdue only", value=False)

        goal_filter_id = goal_options.get(goal_filter_label) if goal_filter_label != "All Goals" else None
        tasks = services.tasks.list_tasks(
            status=status_filter,
            priority=prio_filter,
            goal_id=goal_filter_id,
            search=search_query,
            overdue_only=overdue_only,
        )

        st.caption(f"Showing **{len(tasks)}** task(s).")

        if not tasks:
            render_empty_state(
                "📝",
                "No matching tasks found",
                "Try clearing filters or add a new task in the 'Add New Task' tab.",
            )
        else:
            for task in tasks:
                overdue_tag = badge_html("Overdue", "high") if task.is_overdue else ""
                goal_tag = f" • 🎯 {task.goal_title}" if task.goal_title else ""
                due_text = task.deadline or "No deadline"
                resched_text = f" • Rescheduled {task.reschedule_count}x" if task.reschedule_count > 0 else ""

                with st.container(border=True):
                    top_l, top_r = st.columns([3.2, 1.3])
                    with top_l:
                        st.markdown(
                            f"**{task.title}** {priority_badge_html(task.priority.value)} "
                            f"{status_badge_html(task.status.value)} {overdue_tag}  \n"
                            f"<small>#{task.id} • Due `{due_text}` • {task.estimated_duration_minutes}m{goal_tag}{resched_text}</small>",
                            unsafe_allow_html=True,
                        )
                        if task.description:
                            st.caption(task.description)
                    with top_r:
                        qc1, qc2 = st.columns(2)
                        with qc1:
                            if task.status != TaskStatus.COMPLETED:
                                if st.button("✓ Done", key=f"complete_task_{task.id}", use_container_width=True):
                                    services.tasks.update_task(
                                        task.id,
                                        TaskUpdate(status=TaskStatus.COMPLETED, change_reason="Marked completed"),
                                    )
                                    st.rerun()
                        with qc2:
                            if task.status == TaskStatus.PENDING:
                                if st.button("▶ Start", key=f"start_task_{task.id}", use_container_width=True):
                                    services.tasks.update_task(
                                        task.id,
                                        TaskUpdate(status=TaskStatus.IN_PROGRESS, change_reason="Started task"),
                                    )
                                    st.rerun()

                    with st.expander(f"Edit or Delete Task #{task.id}"):
                        with st.form(f"edit_task_{task.id}"):
                            ec1, ec2 = st.columns([2, 1])
                            with ec1:
                                e_title = st.text_input("Title", value=task.title, key=f"et_title_{task.id}")
                                e_desc = st.text_area("Description", value=task.description, key=f"et_desc_{task.id}")
                                e_reason = st.text_input(
                                    "Change / Reschedule Reason (optional)",
                                    key=f"et_reason_{task.id}",
                                    placeholder="e.g., Waiting on review feedback",
                                )
                            with ec2:
                                e_prio = st.selectbox(
                                    "Priority",
                                    [p.value for p in TaskPriority],
                                    index=[p.value for p in TaskPriority].index(task.priority.value),
                                    key=f"et_prio_{task.id}",
                                )
                                e_status = st.selectbox(
                                    "Status",
                                    [s.value for s in TaskStatus],
                                    index=[s.value for s in TaskStatus].index(task.status.value),
                                    key=f"et_status_{task.id}",
                                )
                                e_has_due = st.checkbox(
                                    "Has deadline",
                                    value=task.deadline is not None,
                                    key=f"et_has_due_{task.id}",
                                )
                                default_due = date.fromisoformat(task.deadline[:10]) if task.deadline else date.today()
                                e_due = st.date_input(
                                    "Deadline",
                                    value=default_due,
                                    disabled=not e_has_due,
                                    key=f"et_due_{task.id}",
                                )
                                e_dur = st.number_input(
                                    "Duration (min)",
                                    min_value=5,
                                    max_value=1440,
                                    value=task.estimated_duration_minutes,
                                    step=5,
                                    key=f"et_dur_{task.id}",
                                )
                                current_goal_idx = 0
                                if task.goal_id is not None:
                                    for idx, g_label in enumerate(goal_choices[1:], start=1):
                                        if goal_options.get(g_label) == task.goal_id:
                                            current_goal_idx = idx
                                            break
                                e_goal = st.selectbox(
                                    "Goal",
                                    goal_choices,
                                    index=current_goal_idx,
                                    key=f"et_goal_{task.id}",
                                )

                            if st.form_submit_button("Save Changes", type="primary"):
                                try:
                                    upd = TaskUpdate(
                                        title=e_title,
                                        description=e_desc,
                                        priority=TaskPriority(e_prio),
                                        status=TaskStatus(e_status),
                                        deadline=e_due.isoformat() if e_has_due else None,
                                        clear_deadline=not e_has_due,
                                        estimated_duration_minutes=int(e_dur),
                                        goal_id=goal_options.get(e_goal) if e_goal != "None" else None,
                                        clear_goal=(e_goal == "None"),
                                        change_reason=e_reason,
                                    )
                                    services.tasks.update_task(task.id, upd)
                                    show_success_banner("Task updated successfully.")
                                    st.rerun()
                                except PydanticValidationError as exc:
                                    show_error_banner(format_validation_error(exc))
                                except LifeOSError as exc:
                                    show_error_banner(str(exc))

                        del_col1, del_col2 = st.columns([2, 1])
                        with del_col1:
                            confirm_del = st.checkbox(
                                f"Confirm permanent deletion of '{task.title}'",
                                key=f"confirm_del_task_{task.id}",
                            )
                        with del_col2:
                            if st.button(
                                "🗑 Delete Task",
                                key=f"del_task_{task.id}",
                                disabled=not confirm_del,
                                use_container_width=True,
                            ):
                                services.tasks.delete_task(task.id)
                                show_success_banner("Task deleted.")
                                st.rerun()

    # --- TAB 3: SMART PRIORITIZATION ---
    with tab_priority:
        st.subheader("Deterministic Smart Task Prioritization")
        st.caption(
            "Scores are calculated deterministically (0–100) using Priority (0–35), "
            "Deadline Urgency (0–40), Status (0–10), Duration Quick-Win (0–10), and Goal Link (0–5). "
            "Completed and Cancelled tasks are excluded."
        )
        all_tasks = services.tasks.list_tasks()
        ranked = services.prioritization.prioritize_tasks(all_tasks)
        if not ranked:
            render_empty_state("🧠", "No active tasks to rank", "Add Pending or In Progress tasks to see scores.")
        else:
            df = pd.DataFrame(
                [
                    {
                        "Rank": idx,
                        "Task": r.title,
                        "Score": r.score,
                        "Category": r.category,
                        "Priority": r.priority.value,
                        "Status": r.status.value,
                        "Deadline": r.deadline or "None",
                        "Est (min)": r.estimated_duration_minutes,
                        "Recommendation Reason": r.reason,
                    }
                    for idx, r in enumerate(ranked, start=1)
                ]
            )
            st.dataframe(df, use_container_width=True, hide_index=True)
