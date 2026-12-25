"""End-to-end integration tests covering full LifeOS workflows."""

from __future__ import annotations

from datetime import date
from unittest.mock import patch

from src.container import ServiceContainer
from src.schemas.assistant import AssistantChatRequest
from src.schemas.goal import GoalCreate
from src.schemas.planner import DailyPlanRequest
from src.schemas.task import TaskCreate, TaskPriority, TaskStatus, TaskUpdate


def test_full_lifeos_workflow_end_to_end(services: ServiceContainer) -> None:
    today = date.today()

    # 1. Create a goal and associate tasks
    goal = services.goals.create_goal(GoalCreate(title="Master Python", progress=30))
    t1 = services.tasks.create_task(
        TaskCreate(
            title="Finish Pydantic chapter",
            priority=TaskPriority.HIGH,
            deadline=today.isoformat(),
            estimated_duration_minutes=45,
            goal_id=goal.id,
        ),
        reference_date=today,
    )
    t2 = services.tasks.create_task(
        TaskCreate(
            title="Build SQLite lab",
            priority=TaskPriority.MEDIUM,
            deadline=today.isoformat(),
            estimated_duration_minutes=60,
            goal_id=goal.id,
        ),
        reference_date=today,
    )

    # 2. Verify dashboard metrics reflect live records
    m_before = services.dashboard.get_metrics(reference_date=today)
    assert m_before.total_tasks == 2
    assert m_before.completed_tasks == 0
    assert m_before.active_goals == 1
    assert m_before.daily_productivity_pct == 0.0

    # 3. Generate a daily plan
    plan = services.planner.generate_plan(
        DailyPlanRequest(plan_date=today.isoformat(), start_time="09:00", available_hours=3.0),
        save=True,
    )
    assert len(plan.items) == 2
    assert plan.items[0].task_id == t1.id

    # 4. Complete one task and confirm dashboard + goal linked counts update
    services.tasks.update_task(t1.id, TaskUpdate(status=TaskStatus.COMPLETED), reference_date=today)
    m_after = services.dashboard.get_metrics(reference_date=today)
    assert m_after.completed_tasks == 1
    assert m_after.pending_tasks == 1
    assert m_after.daily_productivity_pct == 50.0
    updated_goal = services.goals.get_goal(goal.id)
    assert updated_goal.linked_task_count == 2
    assert updated_goal.completed_task_count == 1

    # 5. Query AI assistant (mocked Ollama) and verify SQLite grounding
    with patch.object(services.ollama_client, "chat", return_value="Suggestion (not saved): Complete Build SQLite lab next.") as mock_chat:
        reply = services.assistant.send_message(AssistantChatRequest(message="What should I do next?"))
    system_prompt = mock_chat.call_args.args[0][0]["content"]
    assert "Build SQLite lab" in system_prompt
    assert "Master Python" in system_prompt
    assert "Daily Productivity: 50.0%" in system_prompt
    assert reply.session_id >= 1

    # 6. Verify activity history captured all workflow events
    recent_actions = [a["action"] for a in services.activity.get_recent(limit=20)]
    assert "goal_created" in recent_actions
    assert "task_created" in recent_actions
    assert "daily_plan_generated" in recent_actions
    assert "task_completed" in recent_actions
    assert "assistant_query" in recent_actions
