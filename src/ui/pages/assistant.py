"""AI Personal Assistant page powered by local Ollama (Llama 3.2)."""

from __future__ import annotations

import streamlit as st
from pydantic import ValidationError as PydanticValidationError

from src.container import ServiceContainer
from src.exceptions import LifeOSError, OllamaError
from src.schemas.assistant import AssistantChatRequest
from src.ui.components import (
    format_validation_error,
    render_empty_state,
    render_page_header,
    show_error_banner,
)

QUICK_PROMPTS = [
    "What should I complete today?",
    "Which tasks are overdue?",
    "What are my highest-priority tasks?",
    "How many goals are currently active?",
    "How is my productivity this week?",
    "Create a plan for tomorrow.",
    "Which tasks should I complete first?",
    "Summarize my productivity this month.",
]


def render(services: ServiceContainer) -> None:
    render_page_header(
        "AI Personal Assistant",
        "Ask natural-language questions grounded strictly in your LifeOS SQLite database.",
        badge_text=f"Ollama • {services.ollama_client.model}",
    )

    # Check Ollama health (cached in session_state with manual Retry)
    if "ollama_health" not in st.session_state:
        st.session_state["ollama_health"] = services.assistant.check_health()

    health = st.session_state["ollama_health"]
    hc1, hc2 = st.columns([4, 1])
    with hc1:
        if health.is_available and health.model_available:
            st.success(f"🟢 {health.message}")
        elif health.is_available and not health.model_available:
            st.warning(f"🟡 {health.message}")
        else:
            st.error(
                f"🔴 **Ollama unavailable:** {health.message}  \n"
                "All non-AI modules (Tasks, Goals, Prioritization, Daily Planner, Analytics) remain fully functional."
            )
    with hc2:
        if st.button("🔄 Retry Connection", use_container_width=True):
            st.session_state["ollama_health"] = services.assistant.check_health()
            st.rerun()

    st.caption(
        "AI responses use bounded SQLite context (never the full database). "
        "Suggestions are clearly marked and never automatically edit your saved tasks."
    )

    # Session Management Sidebar Row
    sessions = services.assistant.list_sessions(limit=25)
    sc1, sc2, sc3 = st.columns([2.6, 1, 1])
    with sc1:
        session_options = {f"#{s.id} — {s.title} ({s.message_count} msgs)": s.id for s in sessions}
        labels = ["➕ Start New Conversation"] + list(session_options.keys())
        current_id = st.session_state.get("active_chat_session_id")
        default_idx = 0
        if current_id is not None:
            for idx, label in enumerate(labels[1:], start=1):
                if session_options[label] == current_id:
                    default_idx = idx
                    break
        selected_label = st.selectbox("Conversation Session", labels, index=default_idx)
        active_session_id = session_options.get(selected_label) if selected_label != labels[0] else None
        st.session_state["active_chat_session_id"] = active_session_id
    with sc2:
        st.write("")
        if st.button("New Session", use_container_width=True):
            created = services.assistant.create_session("New Conversation")
            st.session_state["active_chat_session_id"] = created.id
            st.rerun()
    with sc3:
        st.write("")
        if active_session_id is not None:
            if st.button("Delete Session", use_container_width=True):
                services.assistant.delete_session(active_session_id)
                st.session_state["active_chat_session_id"] = None
                st.rerun()

    # Quick Prompt Suggestions
    with st.expander("Quick Productivity Questions", expanded=not bool(active_session_id)):
        q_cols = st.columns(4)
        for idx, q_text in enumerate(QUICK_PROMPTS):
            with q_cols[idx % 4]:
                if st.button(q_text, key=f"qp_{idx}", use_container_width=True):
                    st.session_state["pending_quick_prompt"] = q_text
                    st.rerun()

    # Display Chat History
    messages = (
        services.assistant.get_messages(active_session_id)
        if active_session_id is not None
        else []
    )
    if not messages:
        render_empty_state(
            "💬",
            "Ask LifeOS anything about your productivity",
            "Select a quick question above or type a message below.",
        )
    else:
        for msg in messages:
            with st.chat_message(msg.role):
                if msg.role == "assistant":
                    st.markdown(
                        '<span class="suggestion-pill">AI Response / Suggestion (not saved as edits)</span>',
                        unsafe_allow_html=True,
                    )
                st.markdown(msg.content)
                if msg.role == "assistant" and msg.context_summary:
                    st.caption(
                        f"Model: `{msg.model_used or services.ollama_client.model}` • "
                        f"Context used: {msg.context_summary}"
                    )

    # Handle quick prompt or chat input
    queued_prompt = st.session_state.pop("pending_quick_prompt", None)
    user_input = st.chat_input("Ask about your tasks, goals, overdue items, or daily schedule...")
    prompt_to_send = queued_prompt or user_input

    if prompt_to_send:
        with st.chat_message("user"):
            st.markdown(prompt_to_send)

        try:
            req = AssistantChatRequest(session_id=active_session_id, message=prompt_to_send)
            with st.chat_message("assistant"):
                with st.spinner(f"Thinking with {services.ollama_client.model}..."):
                    reply = services.assistant.send_message(req)
                st.session_state["active_chat_session_id"] = reply.session_id
                st.markdown(
                    '<span class="suggestion-pill">AI Response / Suggestion (not saved as edits)</span>',
                    unsafe_allow_html=True,
                )
                st.markdown(reply.assistant_message)
                st.caption(
                    f"Model: `{reply.model_used}` • Context used: {reply.context_summary}"
                )
            st.rerun()
        except PydanticValidationError as exc:
            show_error_banner(format_validation_error(exc))
        except OllamaError as exc:
            st.session_state["ollama_health"] = services.assistant.check_health()
            show_error_banner(
                f"{exc}\n\nYou can continue using Tasks, Goals, Planner, and Analytics offline, "
                "or click **Retry Connection** once Ollama is ready."
            )
        except LifeOSError as exc:
            show_error_banner(str(exc))
