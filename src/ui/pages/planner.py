"""Daily Planner & Missed Task Detection page."""

from __future__ import annotations

from datetime import date, time

import pandas as pd
import streamlit as st
from pydantic import ValidationError as PydanticValidationError

from src.container import ServiceContainer
from src.exceptions import LifeOSError, OllamaError
from src.schemas.planner import DailyPlanRequest
from src.schemas.task import TaskStatus, TaskUpdate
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
        "Daily Planner",
        "Generate realistic time-boxed schedules and recover overdue or missed tasks.",
        badge_text="Schedule + Missed Tasks",
    )

    tab_plan, tab_missed, tab_history = st.tabs(
        ["🗓 Generate Daily Plan", "⚠️ Missed Task Detection", "📚 Saved Plans"]
    )

    # --- TAB 1: DAILY PLANNER ---
    with tab_plan:
        st.info(
            "Generated plans **never automatically modify** your saved tasks or deadlines. "
            "Use the confirmation actions below if you want to apply any status or deadline updates.",
            icon="🔒",
        )

        with st.form("daily_plan_form"):
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                plan_date = st.date_input("Plan Date", value=date.today())
            with c2:
                start_time_val = st.time_input("Start Time", value=time(9, 0))
            with c3:
                available_hours = st.number_input(
                    "Available Hours", min_value=0.5, max_value=16.0, value=6.0, step=0.5
                )
            with c4:
                break_minutes = st.number_input(
                    "Buffer Between Tasks (min)", min_value=0, max_value=60, value=10, step=5
                )

            use_ai = st.checkbox(
                "Add optional AI scheduling commentary via Ollama (Llama 3.2)",
                value=False,
            )
            generate_clicked = st.form_submit_button("Generate Daily Plan", type="primary")

        if generate_clicked:
            ai_warning = None
            ai_provider = None
            if use_ai:
                def _provider(payload: dict[str, object]) -> str:
                    nonlocal ai_warning
                    try:
                        return services.assistant.generate_plan_commentary(payload)
                    except OllamaError as exc:
                        ai_warning = str(exc)
                        return ""

                ai_provider = _provider

            try:
                req = DailyPlanRequest(
                    plan_date=plan_date.isoformat(),
                    start_time=start_time_val.strftime("%H:%M"),
                    available_hours=float(available_hours),
                    break_minutes=int(break_minutes),
                    use_ai_enhancement=use_ai,
                )
                with st.spinner("Building your optimized daily plan..."):
                    plan = services.planner.generate_plan(req, ai_notes_provider=ai_provider, save=True)
                st.session_state["active_plan_id"] = plan.id
                if ai_warning:
                    st.warning(
                        f"Deterministic schedule saved, but Ollama commentary was unavailable: {ai_warning}"
                    )
                else:
                    show_success_banner(f"Daily plan generated and saved for {plan.plan_date}.")
            except PydanticValidationError as exc:
                show_error_banner(format_validation_error(exc))
            except LifeOSError as exc:
                show_error_banner(str(exc))

        active_plan = None
        if "active_plan_id" in st.session_state:
            try:
                active_plan = services.planner.get_plan(int(st.session_state["active_plan_id"]))
            except LifeOSError:
                active_plan = None
        if active_plan is None:
            active_plan = services.planner.get_latest_plan_for_date(plan_date.isoformat())

        if active_plan is None:
            render_empty_state(
                "🗓",
                "No daily plan generated yet",
                "Choose your available hours above and click 'Generate Daily Plan'.",
            )
        else:
            st.subheader(f"Schedule for {active_plan.plan_date}")
            st.caption(active_plan.summary)

            m1, m2, m3 = st.columns(3)
            m1.metric("Available Budget", f"{active_plan.available_minutes} min")
            m2.metric("Scheduled Time", f"{active_plan.total_planned_minutes} min")
            m3.metric("Remaining Free Time", f"{active_plan.remaining_minutes} min")

            if active_plan.ai_notes:
                with st.container(border=True):
                    st.markdown(
                        '<span class="suggestion-pill">AI Suggestion (not saved as task edits)</span>',
                        unsafe_allow_html=True,
                    )
                    st.write(active_plan.ai_notes)

            if active_plan.items:
                st.markdown("#### Planned Activities")
                for item in active_plan.items:
                    with st.container(border=True):
                        lc, rc = st.columns([3.2, 1.3])
                        with lc:
                            st.markdown(
                                f"**{item.suggested_start} – {item.suggested_end}** &nbsp; "
                                f"**{item.task_title}** {priority_badge_html(item.priority.value)} "
                                f"{badge_html(f'Score {item.priority_score}', 'info')} "
                                f"{status_badge_html(item.status)}  \n"
                                f"<small>Duration: {item.duration_minutes}m • {item.reason}</small>",
                                unsafe_allow_html=True,
                            )
                        with rc:
                            if item.id is not None:
                                b1, b2 = st.columns(2)
                                with b1:
                                    if item.status != "Completed" and st.button(
                                        "✓ Done", key=f"plan_done_{item.id}", use_container_width=True
                                    ):
                                        services.planner.update_plan_item_status(item.id, "Completed")
                                        st.rerun()
                                with b2:
                                    if item.status != "Missed" and st.button(
                                        "Missed", key=f"plan_miss_{item.id}", use_container_width=True
                                    ):
                                        services.planner.update_plan_item_status(item.id, "Missed")
                                        st.rerun()
            else:
                render_empty_state(
                    "☕",
                    "No tasks fit or no active tasks available",
                    "Add Pending/In Progress tasks or increase your available hours.",
                )

            if active_plan.unscheduled_tasks:
                st.markdown("#### Tasks That Could Not Fit")
                st.warning(
                    f"{len(active_plan.unscheduled_tasks)} active task(s) exceeded your available time budget."
                )
                udf = pd.DataFrame(
                    [
                        {
                            "Task": u.task_title,
                            "Priority": u.priority.value,
                            "Score": u.priority_score,
                            "Duration (min)": u.duration_minutes,
                            "Deadline": u.deadline or "None",
                            "Reason Deferred": u.reason,
                        }
                        for u in active_plan.unscheduled_tasks
                    ]
                )
                st.dataframe(udf, use_container_width=True, hide_index=True)

    # --- TAB 2: MISSED TASK DETECTION ---
    with tab_missed:
        st.subheader("Missed, Overdue & Repeatedly Rescheduled Tasks")
        st.caption(
            "All listed reasons come strictly from recorded SQLite deadlines, plan outcomes, and task history."
        )
        missed = services.missed_tasks.detect_missed_tasks()
        if not missed:
            render_empty_state(
                "✅",
                "Zero missed tasks detected!",
                "All active tasks are on track with no overdue deadlines or missed plan blocks.",
            )
        else:
            for item in missed:
                cat_badges = " ".join(badge_html(c, "high") for c in item.categories)
                with st.container(border=True):
                    st.markdown(
                        f"**{item.title}** {priority_badge_html(item.priority.value)} "
                        f"{status_badge_html(item.status.value)} {cat_badges}",
                        unsafe_allow_html=True,
                    )
                    st.markdown("**Recorded evidence:**")
                    for r in item.recorded_reasons:
                        st.markdown(f"- {r}")
                    st.markdown(f"**Suggested next action:** {item.suggested_action}")

                    with st.expander("Confirm Manual Action (Optional)"):
                        ac1, ac2, ac3 = st.columns([1.4, 1.4, 1.2])
                        with ac1:
                            new_due = st.date_input(
                                "New Deadline",
                                value=date.fromisoformat(item.suggested_reschedule_date),
                                key=f"resched_date_{item.task_id}",
                            )
                        with ac2:
                            if st.button(
                                "Confirm Reschedule",
                                key=f"confirm_resched_{item.task_id}",
                                use_container_width=True,
                            ):
                                services.tasks.update_task(
                                    item.task_id,
                                    TaskUpdate(
                                        deadline=new_due.isoformat(),
                                        change_reason="User-confirmed reschedule from Missed Task Detection",
                                    ),
                                )
                                show_success_banner(f"Rescheduled '{item.title}' to {new_due.isoformat()}.")
                                st.rerun()
                        with ac3:
                            if st.button(
                                "Mark Completed",
                                key=f"miss_done_{item.task_id}",
                                use_container_width=True,
                            ):
                                services.tasks.update_task(
                                    item.task_id,
                                    TaskUpdate(
                                        status=TaskStatus.COMPLETED,
                                        change_reason="User-confirmed completion from Missed Task Detection",
                                    ),
                                )
                                show_success_banner(f"Completed '{item.title}'.")
                                st.rerun()

    # --- TAB 3: SAVED PLANS ---
    with tab_history:
        st.subheader("Saved Daily Plans")
        plans = services.planner.list_plans(limit=25)
        if not plans:
            render_empty_state("📚", "No saved plans yet", "Generated daily plans are stored in SQLite.")
        else:
            df = pd.DataFrame(
                [
                    {
                        "ID": p["id"],
                        "Date": p["plan_date"],
                        "Start": p["start_time"],
                        "Budget (m)": p["available_minutes"],
                        "Planned (m)": p["total_planned_minutes"],
                        "Tasks": p["item_count"],
                        "Source": p["source"],
                        "Created": str(p["created_at"]).replace("T", " "),
                    }
                    for p in plans
                ]
            )
            st.dataframe(df, use_container_width=True, hide_index=True)

            pick_id = st.selectbox(
                "Load saved plan into Daily Plan view",
                [p["id"] for p in plans],
                format_func=lambda pid: next(
                    f"Plan #{p['id']} — {p['plan_date']} ({p['item_count']} tasks)"
                    for p in plans
                    if p["id"] == pid
                ),
            )
            b_load, b_del = st.columns([1, 1])
            with b_load:
                if st.button("Open Plan", use_container_width=True):
                    st.session_state["active_plan_id"] = int(pick_id)
                    show_success_banner(f"Loaded Plan #{pick_id}. Switch to 'Generate Daily Plan' tab.")
            with b_del:
                if st.button("Delete Selected Plan", use_container_width=True):
                    services.planner.delete_plan(int(pick_id))
                    if st.session_state.get("active_plan_id") == int(pick_id):
                        st.session_state.pop("active_plan_id", None)
                    show_success_banner(f"Deleted Plan #{pick_id}.")
                    st.rerun()
