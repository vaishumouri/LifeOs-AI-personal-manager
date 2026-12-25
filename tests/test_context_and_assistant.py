"""Tests for bounded ContextBuilder and AssistantService with mocked Ollama."""

from __future__ import annotations

from datetime import date
from unittest.mock import patch

from src.container import ServiceContainer
from src.schemas.assistant import AssistantChatRequest
from src.schemas.goal import GoalCreate
from src.schemas.task import TaskCreate, TaskPriority


def test_context_builder_enforces_record_and_char_limits(services: ServiceContainer) -> None:
    today = date(2026, 12, 24)
    long_desc = "Detailed note " * 40
    for i in range(6):
        services.tasks.create_task(
            TaskCreate(
                title=f"Task {i}",
                description=long_desc,
                priority=TaskPriority.HIGH,
                deadline="2026-12-20",
            ),
            reference_date=today,
        )
    for i in range(4):
        services.goals.create_goal(GoalCreate(title=f"Goal {i}", description=long_desc))

    context_text, summary = services.context_builder.build_context(
        "Which tasks are overdue and how are my goals and weekly productivity?",
        reference_date=today,
    )
    # test_config caps max chars at 1800, max tasks at 3, max goals at 2
    assert len(context_text) <= services.config.ai_max_context_chars
    assert "SUMMARY METRICS" in context_text
    assert "OVERDUE / MISSED TASKS" in context_text
    assert "3 missed/overdue tasks" in summary
    assert "showing 3 of 6" in context_text or "[Context truncated to limit]" in context_text


def test_assistant_persists_session_and_bounds_history(services: ServiceContainer) -> None:
    services.tasks.create_task(TaskCreate(title="Ship release", priority=TaskPriority.HIGH))

    with patch.object(services.ollama_client, "chat", return_value="Suggestion (not saved): Ship release first.") as mock_chat:
        r1 = services.assistant.send_message(AssistantChatRequest(message="What should I complete today?"))
        r2 = services.assistant.send_message(
            AssistantChatRequest(session_id=r1.session_id, message="Any goals active?")
        )
        r3 = services.assistant.send_message(
            AssistantChatRequest(session_id=r1.session_id, message="Summarize my week.")
        )

    assert r1.session_id == r2.session_id == r3.session_id
    assert r1.is_suggestion_only is True
    # Third call sends system prompt + bounded history (max 4 messages) + new user message = 6 max
    sent_messages = mock_chat.call_args.args[0]
    assert sent_messages[0]["role"] == "system"
    assert "Ship release" in sent_messages[0]["content"]
    assert len(sent_messages) <= 1 + services.config.ai_max_chat_history_messages + 1

    saved_msgs = services.assistant.get_messages(r1.session_id)
    assert len(saved_msgs) == 6
    logs = services.activity.get_recent(entity_type="assistant")
    assert len(logs) == 3
