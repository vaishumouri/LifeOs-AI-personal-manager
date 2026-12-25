"""Clean SaaS-inspired CSS styling for the LifeOS Streamlit interface."""

from __future__ import annotations

import streamlit as st

CUSTOM_CSS = """
<style>
/* Tighten overall top padding while keeping clean breathing room */
.block-container {
    padding-top: 1.5rem;
    padding-bottom: 2.5rem;
    max-width: 1280px;
}

/* Sidebar visual polish */
section[data-testid="stSidebar"] {
    border-right: 1px solid rgba(148, 163, 184, 0.25);
}

.lifeos-brand {
    padding: 0.25rem 0 0.75rem 0;
    margin-bottom: 0.5rem;
    border-bottom: 1px solid rgba(148, 163, 184, 0.25);
}

.lifeos-brand-title {
    font-size: 1.45rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    color: #4F46E5;
    margin: 0;
    line-height: 1.2;
}

.lifeos-brand-sub {
    font-size: 0.78rem;
    opacity: 0.75;
    margin: 0.15rem 0 0 0;
}

/* Page header */
.lifeos-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    padding-bottom: 0.75rem;
    margin-bottom: 1.1rem;
    border-bottom: 1px solid rgba(148, 163, 184, 0.28);
}

.lifeos-header h1 {
    margin: 0;
    font-size: 1.75rem;
    font-weight: 700;
    letter-spacing: -0.02em;
}

.lifeos-header p {
    margin: 0.2rem 0 0 0;
    font-size: 0.92rem;
    opacity: 0.78;
}

/* KPI Metric Cards */
.kpi-card {
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(148, 163, 184, 0.28);
    border-top: 3px solid var(--kpi-accent, #4F46E5);
    border-radius: 10px;
    padding: 0.85rem 1rem;
    margin-bottom: 0.75rem;
}

.kpi-label {
    font-size: 0.76rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    opacity: 0.72;
    margin-bottom: 0.25rem;
}

.kpi-value {
    font-size: 1.65rem;
    font-weight: 750;
    line-height: 1.15;
    margin: 0;
}

.kpi-sub {
    font-size: 0.76rem;
    opacity: 0.7;
    margin-top: 0.25rem;
}

/* Soft content card */
.lifeos-card {
    border: 1px solid rgba(148, 163, 184, 0.28);
    border-radius: 10px;
    padding: 0.9rem 1.05rem;
    margin-bottom: 0.75rem;
}

/* Status & Priority Badges */
.badge {
    display: inline-block;
    padding: 0.14rem 0.55rem;
    border-radius: 999px;
    font-size: 0.73rem;
    font-weight: 600;
    line-height: 1.3;
    margin-right: 0.25rem;
    white-space: nowrap;
}

.badge-high { background: rgba(220, 38, 38, 0.14); color: #DC2626; }
.badge-critical { background: rgba(185, 28, 28, 0.18); color: #B91C1C; }
.badge-medium { background: rgba(217, 119, 6, 0.15); color: #B45309; }
.badge-low { background: rgba(5, 150, 105, 0.14); color: #047857; }
.badge-info { background: rgba(79, 70, 229, 0.14); color: #4338CA; }
.badge-neutral { background: rgba(100, 116, 139, 0.16); color: #475569; }

/* Empty state box */
.empty-state {
    border: 1px dashed rgba(148, 163, 184, 0.45);
    border-radius: 10px;
    padding: 1.75rem 1.2rem;
    text-align: center;
    margin: 0.6rem 0;
}

.empty-state .empty-icon {
    font-size: 1.9rem;
    margin-bottom: 0.35rem;
}

.empty-state .empty-title {
    font-size: 1rem;
    font-weight: 650;
    margin-bottom: 0.2rem;
}

.empty-state .empty-msg {
    font-size: 0.86rem;
    opacity: 0.75;
}

/* Suggestion disclaimer banner */
.suggestion-pill {
    display: inline-block;
    font-size: 0.72rem;
    font-weight: 600;
    padding: 0.12rem 0.5rem;
    border-radius: 6px;
    background: rgba(79, 70, 229, 0.12);
    color: #4F46E5;
    margin-bottom: 0.35rem;
}
</style>
"""


def inject_theme() -> None:
    """Inject LifeOS CSS once per Streamlit rerun."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
