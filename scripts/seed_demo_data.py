"""Optional standalone script to populate LifeOS with realistic demo data.

Uses the existing LifeOS services (never hardcodes data inside the UI or services).
Safe by default: refuses to overwrite existing data and skips seeding if records
already exist in `tasks` or `goals`.

Usage (from project root):
    python scripts/seed_demo_data.py
"""

from __future__ import annotations

import sys
from datetime import date, datetime, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.container import build_services
from src.schemas.goal import GoalCreate, GoalStatus
from src.schemas.planner import DailyPlanRequest
from src.schemas.task import TaskCreate, TaskPriority, TaskStatus, TaskUpdate


def _iso_at(day: date, hour: int = 10, minute: int = 0) -> str:
    return datetime(day.year, day.month, day.day, hour, minute).isoformat()


def seed_demo_data() -> None:
    services = build_services()

    existing_tasks = services.tasks.list_tasks()
    existing_goals = services.goals.list_goals()
    if existing_tasks or existing_goals:
        print(
            f"Database already contains {len(existing_goals)} goal(s) and "
            f"{len(existing_tasks)} task(s). Skipping demo seed to preserve existing data."
        )
        return

    today = date.today()

    # 1. Create Personal Goals
    g_career = services.goals.create_goal(
        GoalCreate(
            title="Complete Python & AI Portfolio",
            description="Finish LifeOS documentation, automated tests, and showcase demo.",
            target_date=(today + timedelta(days=20)).isoformat(),
            progress=75,
            status=GoalStatus.ACTIVE,
        )
    )
    g_health = services.goals.create_goal(
        GoalCreate(
            title="Consistent Fitness Routine",
            description="Complete 4 workouts per week and track daily walking goals.",
            target_date=(today + timedelta(days=45)).isoformat(),
            progress=45,
            status=GoalStatus.ACTIVE,
        )
    )
    g_finance = services.goals.create_goal(
        GoalCreate(
            title="2027 Personal Budget & Savings Plan",
            description="Review Q4 expenses, cancel unused subscriptions, and set monthly savings.",
            target_date=(today + timedelta(days=10)).isoformat(),
            progress=30,
            status=GoalStatus.ACTIVE,
        )
    )
    g_reading = services.goals.create_goal(
        GoalCreate(
            title="Finish Reading 12 Books in 2026",
            description="Read across technology, productivity, and psychology.",
            target_date=(today - timedelta(days=3)).isoformat(),
            progress=100,
            status=GoalStatus.COMPLETED,
        )
    )

    # 2. Create Tasks across priorities, statuses, and deadlines
    # Overdue tasks
    t_overdue_1 = services.tasks.create_task(
        TaskCreate(
            title="Submit Q4 expense receipts",
            description="Upload scanned receipts for internet, software, and travel reimbursements.",
            priority=TaskPriority.HIGH,
            status=TaskStatus.PENDING,
            deadline=(today - timedelta(days=3)).isoformat(),
            estimated_duration_minutes=30,
            goal_id=g_finance.id,
        )
    )
    services.tasks.create_task(
        TaskCreate(
            title="Renew gym membership",
            description="Compare annual renewal discount before the end-of-year offer expires.",
            priority=TaskPriority.MEDIUM,
            status=TaskStatus.PENDING,
            deadline=(today - timedelta(days=1)).isoformat(),
            estimated_duration_minutes=15,
            goal_id=g_health.id,
        )
    )

    # Due today & in progress
    services.tasks.create_task(
        TaskCreate(
            title="Record LifeOS walkthrough video",
            description="Demonstrate dashboard, smart prioritization, daily planner, and Ollama chat.",
            priority=TaskPriority.HIGH,
            status=TaskStatus.IN_PROGRESS,
            deadline=today.isoformat(),
            estimated_duration_minutes=60,
            goal_id=g_career.id,
        )
    )
    services.tasks.create_task(
        TaskCreate(
            title="Review weekly grocery list",
            description="Plan healthy meals for the upcoming week and restock pantry staples.",
            priority=TaskPriority.LOW,
            status=TaskStatus.PENDING,
            deadline=today.isoformat(),
            estimated_duration_minutes=20,
        )
    )

    # Upcoming tasks (next 7 days)
    services.tasks.create_task(
        TaskCreate(
            title="Draft 2027 savings spreadsheet",
            description="Allocate emergency fund, travel budget, and recurring bills.",
            priority=TaskPriority.HIGH,
            status=TaskStatus.PENDING,
            deadline=(today + timedelta(days=2)).isoformat(),
            estimated_duration_minutes=45,
            goal_id=g_finance.id,
        )
    )
    services.tasks.create_task(
        TaskCreate(
            title="45-minute strength training session",
            description="Full-body workout plus 10 minutes of mobility stretching.",
            priority=TaskPriority.MEDIUM,
            status=TaskStatus.PENDING,
            deadline=(today + timedelta(days=1)).isoformat(),
            estimated_duration_minutes=45,
            goal_id=g_health.id,
        )
    )
    t_rescheduled = services.tasks.create_task(
        TaskCreate(
            title="Audit unused software subscriptions",
            description="Check bank statement for recurring monthly charges to cancel.",
            priority=TaskPriority.MEDIUM,
            status=TaskStatus.PENDING,
            deadline=(today + timedelta(days=2)).isoformat(),
            estimated_duration_minutes=30,
            goal_id=g_finance.id,
        )
    )
    # Reschedule twice to demonstrate "Repeatedly Rescheduled" detection
    services.tasks.update_task(
        t_rescheduled.id,
        TaskUpdate(
            deadline=(today + timedelta(days=4)).isoformat(),
            change_reason="Waiting for monthly credit card statement",
        ),
    )
    services.tasks.update_task(
        t_rescheduled.id,
        TaskUpdate(
            deadline=(today + timedelta(days=6)).isoformat(),
            change_reason="Deferred until weekend review",
        ),
    )

    # Long-term task
    services.tasks.create_task(
        TaskCreate(
            title="Outline next learning project ideas",
            description="Brainstorm 3 practical Python tools to build in Q1 2027.",
            priority=TaskPriority.LOW,
            status=TaskStatus.PENDING,
            deadline=(today + timedelta(days=18)).isoformat(),
            estimated_duration_minutes=60,
            goal_id=g_career.id,
        )
    )

    # Completed tasks spread across recent days/weeks (for meaningful charts)
    completed_specs = [
        ("Write Pytest suite for LifeOS", "Unit and integration tests.", TaskPriority.HIGH, g_career.id, 1, 90),
        ("Design SQLite database schema", "Normalized 8-table design.", TaskPriority.HIGH, g_career.id, 3, 60),
        ("Morning 5km run", "Easy pace outdoor run.", TaskPriority.MEDIUM, g_health.id, 0, 35),
        ("Finish book #12 summary notes", "Key takeaways saved.", TaskPriority.LOW, g_reading.id, 5, 40),
        ("Update project README & user manual", "Clear Windows setup docs.", TaskPriority.MEDIUM, g_career.id, 8, 50),
        ("Cancel old streaming plan", "Saved monthly fee.", TaskPriority.LOW, g_finance.id, 11, 15),
    ]
    completed_updates: list[tuple[str, str, str, int]] = []
    for title, desc, prio, gid, days_ago, duration in completed_specs:
        created = services.tasks.create_task(
            TaskCreate(
                title=title,
                description=desc,
                priority=prio,
                status=TaskStatus.COMPLETED,
                deadline=(today - timedelta(days=days_ago)).isoformat(),
                estimated_duration_minutes=duration,
                goal_id=gid,
            )
        )
        created_ts = _iso_at(today - timedelta(days=days_ago + 1), 9, 30)
        completed_ts = _iso_at(today - timedelta(days=days_ago), 17, 15)
        completed_updates.append((created_ts, completed_ts, completed_ts, created.id))

    with services.db.connection() as conn:
        conn.executemany(
            "UPDATE tasks SET created_at = ?, completed_at = ?, updated_at = ? WHERE id = ?",
            completed_updates,
        )

    # Cancelled task
    services.tasks.create_task(
        TaskCreate(
            title="Attend optional webinar (replaced by docs)",
            description="Recording wasn't needed after reading official docs.",
            priority=TaskPriority.LOW,
            status=TaskStatus.CANCELLED,
            deadline=(today - timedelta(days=2)).isoformat(),
            estimated_duration_minutes=60,
        )
    )

    # 3. Create a past daily plan (triggers "Missed Planned Activity" for overdue task)
    past_plan = services.planner.generate_plan(
        DailyPlanRequest(
            plan_date=(today - timedelta(days=2)).isoformat(),
            start_time="09:00",
            available_hours=4.0,
            break_minutes=10,
        ),
        save=True,
    )
    # Mark the overdue task's past plan block explicitly Missed
    for item in past_plan.items:
        if item.task_id == t_overdue_1.id and item.id is not None:
            services.planner.update_plan_item_status(item.id, "Missed")

    # 4. Generate today's daily plan
    today_plan = services.planner.generate_plan(
        DailyPlanRequest(
            plan_date=today.isoformat(),
            start_time="09:00",
            available_hours=5.0,
            break_minutes=10,
        ),
        save=True,
    )

    metrics = services.dashboard.get_metrics()
    print(
        f"Seeded demo data successfully into {services.config.database_path}!\n"
        f"- Goals: {len(services.goals.list_goals())}\n"
        f"- Tasks: {metrics.total_tasks} (Completed: {metrics.completed_tasks}, "
        f"Pending: {metrics.pending_tasks}, In Progress: {metrics.in_progress_tasks}, "
        f"Overdue: {metrics.overdue_tasks}, Cancelled: {metrics.cancelled_tasks})\n"
        f"- Saved Daily Plans: 2 (past #{past_plan.id}, today #{today_plan.id})"
    )


if __name__ == "__main__":
    seed_demo_data()
