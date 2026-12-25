"""Pydantic schemas for the AI Personal Assistant and Ollama health checks."""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class OllamaHealthStatus(BaseModel):
    """Structured status returned by Ollama health checks."""

    is_available: bool
    model_available: bool
    base_url: str
    configured_model: str
    available_models: List[str] = Field(default_factory=list)
    message: str


class AssistantChatRequest(BaseModel):
    """Validation model for a user message to the AI personal assistant."""

    model_config = ConfigDict(str_strip_whitespace=True)

    session_id: Optional[int] = Field(default=None, ge=1)
    message: str = Field(..., min_length=1, max_length=2000)

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Please enter a question or prompt before sending.")
        return cleaned


class AssistantChatResponse(BaseModel):
    """Structured response produced by the AI personal assistant service."""

    session_id: int
    user_message: str
    assistant_message: str
    model_used: str
    context_summary: str
    is_suggestion_only: bool = True
    created_at: str


class ChatSessionSchema(BaseModel):
    """Saved chat session metadata."""

    id: int
    title: str
    created_at: str
    updated_at: str
    message_count: int = 0


class ChatMessageSchema(BaseModel):
    """Saved chat message entry."""

    id: int
    session_id: int
    role: str
    content: str
    context_summary: str = ""
    model_used: str = ""
    created_at: str
