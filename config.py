"""Centralized configuration for LifeOS – AI-Powered Personal Life Manager.

Loads settings from environment variables and an optional `.env` file without
hardcoding secrets or requiring third-party config frameworks.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - fallback when python-dotenv is absent
    load_dotenv = None

# Project root directory (works reliably on Windows, macOS, and Linux)
BASE_DIR: Path = Path(__file__).resolve().parent

# Load .env file if present without overriding explicitly exported env vars
_ENV_PATH = BASE_DIR / ".env"
if load_dotenv is not None and _ENV_PATH.exists():
    load_dotenv(dotenv_path=_ENV_PATH, override=False)


def _get_int(name: str, default: int, minimum: int = 1) -> int:
    """Safely parse a positive integer environment variable."""
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw.strip())
    except ValueError:
        return default
    return max(value, minimum)


def _resolve_db_path(raw_path: str) -> Path:
    """Resolve database path relative to the project root unless absolute."""
    path = Path(raw_path.strip())
    if not path.is_absolute():
        path = BASE_DIR / path
    return path


@dataclass(frozen=True)
class AppConfig:
    """Immutable application settings loaded from the environment."""

    app_name: str
    app_env: str
    log_level: str
    database_path: Path
    log_file_path: Path
    ollama_base_url: str
    ollama_model: str
    ollama_timeout_seconds: int
    ai_max_context_tasks: int
    ai_max_context_goals: int
    ai_max_context_activities: int
    ai_max_description_chars: int
    ai_max_chat_history_messages: int
    ai_max_context_chars: int


def load_config(database_path_override: str | Path | None = None) -> AppConfig:
    """Build an AppConfig instance from current environment variables."""
    raw_db = (
        str(database_path_override)
        if database_path_override is not None
        else os.getenv("DATABASE_PATH", "data/lifeos.db")
    )
    ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").strip().rstrip("/")
    ollama_model = os.getenv("OLLAMA_MODEL", "llama3.2:3b").strip() or "llama3.2:3b"

    return AppConfig(
        app_name=os.getenv("APP_NAME", "LifeOS").strip() or "LifeOS",
        app_env=os.getenv("APP_ENV", "development").strip() or "development",
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper() or "INFO",
        database_path=_resolve_db_path(raw_db),
        log_file_path=BASE_DIR / "logs" / "lifeos.log",
        ollama_base_url=ollama_url or "http://localhost:11434",
        ollama_model=ollama_model,
        ollama_timeout_seconds=_get_int("OLLAMA_TIMEOUT_SECONDS", 60, minimum=1),
        ai_max_context_tasks=_get_int("AI_MAX_CONTEXT_TASKS", 15, minimum=1),
        ai_max_context_goals=_get_int("AI_MAX_CONTEXT_GOALS", 10, minimum=1),
        ai_max_context_activities=_get_int("AI_MAX_CONTEXT_ACTIVITIES", 10, minimum=1),
        ai_max_description_chars=_get_int("AI_MAX_DESCRIPTION_CHARS", 200, minimum=20),
        ai_max_chat_history_messages=_get_int("AI_MAX_CHAT_HISTORY_MESSAGES", 10, minimum=2),
        ai_max_context_chars=_get_int("AI_MAX_CONTEXT_CHARS", 6000, minimum=500),
    )


# Default shared configuration instance
CONFIG: AppConfig = load_config()
