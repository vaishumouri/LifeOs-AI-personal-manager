"""Centralized environment-based configuration for LifeOS FastAPI backend."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None

# Backend root (backend/) and workspace root (LifeOS_AI_Personal_Manager/)
BACKEND_DIR: Path = Path(__file__).resolve().parent.parent
PROJECT_ROOT: Path = BACKEND_DIR.parent

# Load root .env if present without overriding exported env vars
_ROOT_ENV = PROJECT_ROOT / ".env"
_BACKEND_ENV = BACKEND_DIR / ".env"
if load_dotenv is not None:
    if _ROOT_ENV.exists():
        load_dotenv(dotenv_path=_ROOT_ENV, override=False)
    if _BACKEND_ENV.exists():
        load_dotenv(dotenv_path=_BACKEND_ENV, override=False)


def _get_int(name: str, default: int, minimum: int = 1) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw.strip())
    except ValueError:
        return default
    return max(value, minimum)


def _get_float(name: str, default: float, minimum: float = 0.5) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = float(raw.strip())
    except ValueError:
        return default
    return max(value, minimum)


def _resolve_db_path(raw_path: str) -> Path:
    path = Path(raw_path.strip())
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return path


def _parse_cors_origins(raw: str) -> Tuple[str, ...]:
    items = [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]
    return tuple(items) if items else ("http://localhost:5173", "http://127.0.0.1:5173")


@dataclass(frozen=True)
class AppConfig:
    """Immutable backend configuration loaded from environment variables."""

    app_name: str
    app_env: str
    log_level: str
    database_path: Path
    log_file_path: Path
    cors_origins: Tuple[str, ...]
    ollama_base_url: str
    ollama_model: str
    ollama_timeout_seconds: int
    ai_max_context_tasks: int
    ai_max_context_goals: int
    ai_max_context_activities: int
    ai_max_description_chars: int
    ai_max_chat_history_messages: int
    ai_max_context_chars: int
    default_daily_hours: float


def load_config(database_path_override: str | Path | None = None) -> AppConfig:
    raw_db = (
        str(database_path_override)
        if database_path_override is not None
        else os.getenv("DATABASE_PATH", "data/lifeos.db")
    )
    ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").strip().rstrip("/")
    ollama_model = os.getenv("OLLAMA_MODEL", "llama3.2:3b").strip() or "llama3.2:3b"
    cors_raw = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173",
    )

    return AppConfig(
        app_name=os.getenv("APP_NAME", "LifeOS").strip() or "LifeOS",
        app_env=os.getenv("APP_ENV", "development").strip() or "development",
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper() or "INFO",
        database_path=_resolve_db_path(raw_db),
        log_file_path=PROJECT_ROOT / "logs" / "lifeos_api.log",
        cors_origins=_parse_cors_origins(cors_raw),
        ollama_base_url=ollama_url or "http://localhost:11434",
        ollama_model=ollama_model,
        ollama_timeout_seconds=_get_int("OLLAMA_TIMEOUT_SECONDS", 60, minimum=1),
        ai_max_context_tasks=_get_int("AI_MAX_CONTEXT_TASKS", 15, minimum=1),
        ai_max_context_goals=_get_int("AI_MAX_CONTEXT_GOALS", 10, minimum=1),
        ai_max_context_activities=_get_int("AI_MAX_CONTEXT_ACTIVITIES", 10, minimum=1),
        ai_max_description_chars=_get_int("AI_MAX_DESCRIPTION_CHARS", 200, minimum=20),
        ai_max_chat_history_messages=_get_int("AI_MAX_CHAT_HISTORY_MESSAGES", 10, minimum=2),
        ai_max_context_chars=_get_int("AI_MAX_CONTEXT_CHARS", 6000, minimum=500),
        default_daily_hours=_get_float("DEFAULT_DAILY_HOURS", 6.0, minimum=0.5),
    )


CONFIG: AppConfig = load_config()
