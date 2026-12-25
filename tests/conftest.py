"""Pytest configuration and shared isolated SQLite fixtures for LifeOS."""

from __future__ import annotations

from pathlib import Path

import pytest

from config import AppConfig
from src.container import ServiceContainer, build_services


@pytest.fixture()
def test_config(tmp_path: Path) -> AppConfig:
    """Return an isolated AppConfig pointing to a temporary SQLite database."""
    return AppConfig(
        app_name="LifeOS-Test",
        app_env="testing",
        log_level="WARNING",
        database_path=tmp_path / "test_lifeos.db",
        log_file_path=tmp_path / "test_lifeos.log",
        ollama_base_url="http://localhost:11434",
        ollama_model="llama3.2:3b",
        ollama_timeout_seconds=10,
        ai_max_context_tasks=3,
        ai_max_context_goals=2,
        ai_max_context_activities=3,
        ai_max_description_chars=60,
        ai_max_chat_history_messages=4,
        ai_max_context_chars=1800,
    )


@pytest.fixture()
def services(test_config: AppConfig) -> ServiceContainer:
    """Return a freshly initialized ServiceContainer backed by a temp SQLite DB."""
    return build_services(db_path=test_config.database_path, config=test_config)
