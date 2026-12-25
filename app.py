"""LifeOS – AI-Powered Personal Life Manager (Streamlit Entry Point).

Thin UI router that initializes SQLite non-destructively, wires modular Python
services, applies global styling, and dispatches navigation to page modules.
"""

from __future__ import annotations

import streamlit as st

from config import CONFIG
from src.container import build_services
from src.exceptions import LifeOSError
from src.logging_config import get_logger
from src.ui.theme import inject_theme
from src.ui.pages import (
    activity,
    analytics,
    assistant,
    dashboard,
    goals,
    planner,
    settings,
    tasks,
)

logger = get_logger("app")

PAGES = {
    "📊 Dashboard": dashboard.render,
    "✅ My Tasks": tasks.render,
    "🎯 My Goals": goals.render,
    "🗓 Daily Planner": planner.render,
    "🤖 AI Assistant": assistant.render,
    "📈 Productivity Analytics": analytics.render,
    "🕒 Activity History": activity.render,
    "⚙️ Settings": settings.render,
}


def main() -> None:
    st.set_page_config(
        page_title=f"{CONFIG.app_name} – AI Personal Life Manager",
        page_icon="🧭",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_theme()

    # Session-scoped Ollama overrides (editable in Settings without mutating .env)
    url_override = st.session_state.get("ollama_base_url_override")
    model_override = st.session_state.get("ollama_model_override")

    try:
        services = build_services(
            ollama_base_url=url_override,
            ollama_model=model_override,
        )
    except LifeOSError as exc:
        st.error(f"Startup Error: {exc}")
        return
    except Exception:
        logger.exception("Unexpected startup failure")
        st.error("An unexpected error occurred while starting LifeOS. Check logs/lifeos.log for details.")
        return

    with st.sidebar:
        st.markdown(
            """
            <div class="lifeos-brand">
                <div class="lifeos-brand-title">🧭 LifeOS</div>
                <div class="lifeos-brand-sub">AI-Powered Personal Life Manager</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        selected_page = st.radio(
            "Navigation",
            list(PAGES.keys()),
            label_visibility="collapsed",
        )

        st.divider()
        st.caption(f"**AI Model:** `{services.ollama_client.model}`")
        st.caption(f"**Database:** `{CONFIG.database_path.name}`")
        health = st.session_state.get("ollama_health")
        if health is not None:
            if health.is_available and health.model_available:
                st.caption("🟢 Ollama Ready")
            elif health.is_available:
                st.caption("🟡 Model Missing")
            else:
                st.caption("🔴 Ollama Offline")
        else:
            st.caption("⚪ Ollama Not Checked Yet")

    try:
        PAGES[selected_page](services)
    except LifeOSError as exc:
        st.error(str(exc), icon="⚠️")
    except Exception:
        logger.exception("Unhandled error while rendering page '%s'", selected_page)
        st.error(
            "Something went wrong while loading this page. "
            "Technical details were saved to `logs/lifeos.log`.",
            icon="⚠️",
        )


if __name__ == "__main__":
    main()
