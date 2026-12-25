"""Reusable UI components and user-friendly error formatting helpers."""

from __future__ import annotations

import html
from typing import Optional

import streamlit as st
from pydantic import ValidationError as PydanticValidationError


def render_page_header(title: str, subtitle: str, badge_text: Optional[str] = None) -> None:
    badge_html = (
        f'<span class="badge badge-info">{html.escape(badge_text)}</span>' if badge_text else ""
    )
    st.markdown(
        f"""
        <div class="lifeos-header">
            <div>
                <h1>{html.escape(title)}</h1>
                <p>{html.escape(subtitle)}</p>
            </div>
            <div>{badge_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metric_card(label: str, value: str | int, subtext: str = "", accent: str = "#4F46E5") -> None:
    sub_html = f'<div class="kpi-sub">{html.escape(subtext)}</div>' if subtext else ""
    st.markdown(
        f"""
        <div class="kpi-card" style="--kpi-accent: {accent};">
            <div class="kpi-label">{html.escape(label)}</div>
            <div class="kpi-value">{html.escape(str(value))}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def badge_html(label: str, variant: str = "neutral") -> str:
    return f'<span class="badge badge-{variant}">{html.escape(label)}</span>'


def priority_badge_html(priority: str) -> str:
    mapping = {
        "Critical": "critical",
        "High": "high",
        "Medium": "medium",
        "Low": "low",
    }
    return badge_html(priority, mapping.get(priority, "neutral"))


def status_badge_html(status: str) -> str:
    mapping = {
        "Completed": "low",
        "Active": "info",
        "In Progress": "info",
        "Pending": "medium",
        "On Hold": "neutral",
        "Cancelled": "neutral",
        "Overdue": "high",
    }
    return badge_html(status, mapping.get(status, "neutral"))


def render_empty_state(icon: str, title: str, message: str) -> None:
    st.markdown(
        f"""
        <div class="empty-state">
            <div class="empty-icon">{icon}</div>
            <div class="empty-title">{html.escape(title)}</div>
            <div class="empty-msg">{html.escape(message)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def format_validation_error(exc: PydanticValidationError) -> str:
    """Convert Pydantic v2 validation errors into concise, user-friendly text."""
    lines = []
    for err in exc.errors():
        loc = ".".join(str(p) for p in err.get("loc", [])) or "Input"
        msg = err.get("msg", "Invalid value")
        # Strip technical "Value error, " prefix when present
        msg = msg.replace("Value error, ", "")
        lines.append(f"**{loc}**: {msg}")
    return "\n".join(f"- {line}" for line in lines)


def show_error_banner(message: str) -> None:
    st.error(message, icon="⚠️")


def show_success_banner(message: str) -> None:
    st.success(message, icon="✅")
