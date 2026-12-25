"""Conversational AI personal assistant service with SQLite chat persistence."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from config import AppConfig, BASE_DIR, CONFIG
from src.ai.context_builder import ContextBuilder
from src.ai.ollama_client import OllamaClient
from src.database.repositories import ChatRepository
from src.exceptions import NotFoundError, OllamaError
from src.logging_config import get_logger
from src.schemas.assistant import (
    AssistantChatRequest,
    AssistantChatResponse,
    ChatMessageSchema,
    ChatSessionSchema,
    OllamaHealthStatus,
)
from src.services.activity_service import ActivityService

logger = get_logger("ai.assistant_service")

_DEFAULT_SYSTEM_TEMPLATE = (
    "You are LifeOS, a local AI personal productivity assistant.\n"
    "Answer strictly from the provided SQLite context and never fabricate tasks, goals, or numbers.\n"
    "Label any advice or draft plans as 'Suggestion (not saved)'.\n\n"
    "Current Date/Time: {current_datetime}\n\n"
    "--- LIFEOS CONTEXT ---\n{lifeos_context}\n--- END CONTEXT ---"
)

_DEFAULT_PLAN_TEMPLATE = (
    "Provide concise scheduling commentary and tips for tasks that could not fit.\n"
    "Do not invent tasks or claim you modified saved tasks.\n\nPlan Data:\n{plan_context}"
)


def _load_template(relative_path: str, fallback: str) -> str:
    path = Path(BASE_DIR) / relative_path
    try:
        if path.exists():
            return path.read_text(encoding="utf-8")
    except OSError:
        logger.warning("Could not read template %s; using built-in default.", path)
    return fallback


class AssistantService:
    """Orchestrates context-aware prompts, bounded history, and Ollama chat."""

    def __init__(
        self,
        ollama_client: OllamaClient,
        context_builder: ContextBuilder,
        chat_repo: ChatRepository,
        activity_service: ActivityService,
        config: Optional[AppConfig] = None,
    ) -> None:
        self.client = ollama_client
        self.context_builder = context_builder
        self.chat_repo = chat_repo
        self.activity_service = activity_service
        self.config = config or CONFIG

    def check_health(self) -> OllamaHealthStatus:
        return self.client.check_health()

    def create_session(self, title: str = "New Conversation") -> ChatSessionSchema:
        session_id = self.chat_repo.create_session(title[:80])
        raw = self.chat_repo.get_session(session_id)
        assert raw is not None
        return ChatSessionSchema.model_validate(raw)

    def list_sessions(self, limit: int = 30) -> List[ChatSessionSchema]:
        return [ChatSessionSchema.model_validate(r) for r in self.chat_repo.list_sessions(limit=limit)]

    def delete_session(self, session_id: int) -> None:
        raw = self.chat_repo.get_session(session_id)
        if raw is None:
            raise NotFoundError(f"Chat session {session_id} was not found.")
        self.chat_repo.delete_session(session_id)

    def get_messages(self, session_id: int, limit: Optional[int] = None) -> List[ChatMessageSchema]:
        return [
            ChatMessageSchema.model_validate(r)
            for r in self.chat_repo.list_messages(session_id=session_id, limit=limit)
        ]

    def send_message(self, request: AssistantChatRequest) -> AssistantChatResponse:
        # Ensure session exists or create one using the opening prompt as title
        if request.session_id is not None:
            if self.chat_repo.get_session(request.session_id) is None:
                raise NotFoundError(f"Chat session {request.session_id} was not found.")
            session_id = request.session_id
        else:
            title = request.message[:60].strip() or "LifeOS Chat"
            session_id = self.chat_repo.create_session(title)

        # Build bounded context strictly from SQLite
        lifeos_context, context_summary = self.context_builder.build_context(request.message)

        template = _load_template(
            "templates/assistant_system_prompt_template.txt",
            _DEFAULT_SYSTEM_TEMPLATE,
        )
        system_prompt = template.format(
            current_datetime=datetime.now().strftime("%Y-%m-%d %H:%M"),
            lifeos_context=lifeos_context,
        )

        # Load bounded recent conversation history before sending
        history_rows = self.chat_repo.list_messages(
            session_id=session_id,
            limit=self.config.ai_max_chat_history_messages,
        )
        llm_messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]
        for row in history_rows:
            if row["role"] in ("user", "assistant"):
                llm_messages.append({"role": row["role"], "content": row["content"]})
        llm_messages.append({"role": "user", "content": request.message})

        # Query Ollama (raises OllamaError subclasses on outage/missing model/bad JSON)
        assistant_reply = self.client.chat(llm_messages, temperature=0.2)

        # Persist user and assistant messages only after successful response
        self.chat_repo.add_message(
            session_id=session_id,
            role="user",
            content=request.message,
            context_summary=context_summary,
            model_used="",
        )
        self.chat_repo.add_message(
            session_id=session_id,
            role="assistant",
            content=assistant_reply,
            context_summary=context_summary,
            model_used=self.client.model,
        )
        self.activity_service.record(
            entity_type="assistant",
            entity_id=session_id,
            action="assistant_query",
            description=f"Queried AI assistant using context: {context_summary}.",
            metadata={"model": self.client.model},
        )

        return AssistantChatResponse(
            session_id=session_id,
            user_message=request.message,
            assistant_message=assistant_reply,
            model_used=self.client.model,
            context_summary=context_summary,
            is_suggestion_only=True,
            created_at=datetime.now().replace(microsecond=0).isoformat(),
        )

    def generate_plan_commentary(self, plan_payload: Dict[str, object]) -> str:
        """Request optional AI scheduling insights for a deterministic daily plan.

        Gracefully raises OllamaError only if caller wants to handle it; callers
        can catch and fall back to deterministic planning.
        """
        template = _load_template(
            "templates/daily_plan_prompt_template.txt",
            _DEFAULT_PLAN_TEMPLATE,
        )
        prompt = template.format(plan_context=json.dumps(plan_payload, indent=2))
        messages = [
            {
                "role": "system",
                "content": (
                    "You are LifeOS daily planner assistant. "
                    "Only comment on the provided tasks. Never invent tasks or claim edits were saved."
                ),
            },
            {"role": "user", "content": prompt},
        ]
        try:
            return self.client.chat(messages, temperature=0.2)
        except OllamaError:
            raise
