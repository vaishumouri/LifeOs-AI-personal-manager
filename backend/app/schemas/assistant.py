"""Pydantic schemas for AI assistant and Ollama health."""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class OllamaHealthStatus(BaseModel):
    is_available: bool
    model_available: bool
    base_url: str
    configured_model: str
    available_models: List[str] = Field(default_factory=list)
    message: str


class AIChatRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    session_id: Optional[int] = Field(default=None, ge=1)
    message: str = Field(..., min_length=1, max_length=2000)

    @field_validator("message")
    @classmethod
    def msg_not_blank(cls, v: str) -> str:
        c = v.strip()
        if not c:
            raise ValueError("Message cannot be empty.")
        return c


class AIChatResponse(BaseModel):
    session_id: int
    user_message: str
    assistant_message: str
    model_used: str
    context_summary: str
    is_suggestion_only: bool = True
    created_at: str


class ChatSessionSchema(BaseModel):
    id: int
    title: str
    created_at: str
    updated_at: str
    message_count: int = 0


class ChatMessageSchema(BaseModel):
    id: int
    session_id: int
    role: str
    content: str
    context_summary: str = ""
    model_used: str = ""
    created_at: str
