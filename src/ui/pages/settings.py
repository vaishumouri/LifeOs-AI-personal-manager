"""Settings page — runtime config inspection, Ollama diagnostics, and database status."""

from __future__ import annotations

import streamlit as st

from src.container import ServiceContainer
from src.ui.components import render_page_header, show_success_banner


def render(services: ServiceContainer) -> None:
    render_page_header(
        "Settings",
        "Inspect LifeOS configuration, test local Ollama connectivity, and check database health.",
        badge_text="System",
    )

    cfg = services.config

    # Ollama Runtime Settings
    st.subheader("Ollama AI Configuration")
    st.caption(
        "Default values come from environment variables (`OLLAMA_BASE_URL`, `OLLAMA_MODEL`). "
        "Changes below apply to the current browser session only — edit `.env` to persist."
    )
    with st.form("ollama_settings_form"):
        c1, c2 = st.columns(2)
        with c1:
            url_input = st.text_input("Ollama Base URL", value=services.ollama_client.base_url)
        with c2:
            model_input = st.text_input("Ollama Model", value=services.ollama_client.model)

        saved = st.form_submit_button("Apply & Test Connection", type="primary")

    if saved:
        clean_url = url_input.strip().rstrip("/") or cfg.ollama_base_url
        clean_model = model_input.strip() or cfg.ollama_model
        st.session_state["ollama_base_url_override"] = clean_url
        st.session_state["ollama_model_override"] = clean_model
        services.ollama_client.base_url = clean_url
        services.ollama_client.model = clean_model
        health = services.ollama_client.check_health()
        st.session_state["ollama_health"] = health
        if health.is_available and health.model_available:
            show_success_banner(health.message)
        elif health.is_available:
            st.warning(health.message)
        else:
            st.error(health.message)
    else:
        if st.button("Test Current Ollama Connection"):
            health = services.ollama_client.check_health()
            st.session_state["ollama_health"] = health
            if health.is_available and health.model_available:
                show_success_banner(health.message)
            elif health.is_available:
                st.warning(health.message)
            else:
                st.error(health.message)

    health = st.session_state.get("ollama_health")
    if health and health.available_models:
        st.markdown("**Detected local Ollama models:**")
        st.code("\n".join(health.available_models))

    st.divider()

    # Context Limits
    st.subheader("AI Context & Safety Limits")
    l1, l2, l3 = st.columns(3)
    l1.metric("Max Context Tasks", cfg.ai_max_context_tasks)
    l2.metric("Max Context Goals", cfg.ai_max_context_goals)
    l3.metric("Max History Messages", cfg.ai_max_chat_history_messages)
    l4, l5, l6 = st.columns(3)
    l4.metric("Max Context Activities", cfg.ai_max_context_activities)
    l5.metric("Max Description Chars", cfg.ai_max_description_chars)
    l6.metric("Max Total Context Chars", cfg.ai_max_context_chars)

    st.divider()

    # Database & Storage Status
    st.subheader("Database & Storage Status")
    db_path = cfg.database_path
    size_kb = round(db_path.stat().st_size / 1024.0, 2) if db_path.exists() else 0.0
    st.write(f"**SQLite Database Path:** `{db_path}`")
    st.write(f"**Database File Size:** `{size_kb} KB`")
    st.write(f"**Log File Path:** `{cfg.log_file_path}`")

    with services.db.connection() as conn:
        table_names = [
            "tasks",
            "goals",
            "task_history",
            "daily_plans",
            "daily_plan_items",
            "activity_logs",
            "chat_sessions",
            "chat_messages",
        ]
        fk_enabled = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
        st.write(f"**Foreign Key Enforcement (`PRAGMA foreign_keys`):** `{'ON' if fk_enabled else 'OFF'}`")
        cols = st.columns(4)
        for idx, tbl in enumerate(table_names):
            count = conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
            with cols[idx % 4]:
                st.metric(tbl, count)

    st.info(
        "To configure defaults permanently, copy `.env.example` to `.env` in the project root "
        "and update `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `DATABASE_PATH`, or context limit values. "
        "Restart Streamlit after changing `.env`."
    )
