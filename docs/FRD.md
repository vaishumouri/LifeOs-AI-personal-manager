# Functional Requirements Document (FRD)

**Project:** LifeOS – AI-Powered Personal Life Manager  
**Version:** 1.0  
**Source of Truth:** [BRD.md](../BRD.md)

---

## 1. Purpose
This document translates the business requirements in `BRD.md` into concrete, testable functional requirements implemented in LifeOS.

## 2. Functional Requirements

> The Implemented labels below refer to the original Streamlit version. React + FastAPI migration parity is partial; see `TASK_TRACKER.md`.

| ID | Module | Requirement | Status |
|---|---|---|---|
| FR-01 | Dashboard | Display Total, Completed, Pending, In Progress, Overdue tasks; Active Goals; Goal Completion %; Daily Productivity % — all computed from SQLite. | Implemented |
| FR-02 | Dashboard | Show Today's Tasks, Upcoming Deadlines (7 days), Overdue Alerts, Top Priorities, Recent Activity, Weekly Productivity chart, Status distribution donut, and Priority mix bar chart. | Implemented |
| FR-03 | Task Management | Full CRUD (Create, Read, Update, Delete with confirmation) for tasks with title, description, priority (`Low`/`Medium`/`High`), status (`Pending`/`In Progress`/`Completed`/`Cancelled`), deadline, estimated duration (5–1440 min), and optional goal link. | Implemented |
| FR-04 | Task Management | Search tasks by title/description/goal and filter by status, priority, goal, and overdue-only flag. | Implemented |
| FR-05 | Task Management | Automatically identify overdue tasks (`deadline < today` and status not in `Completed`/`Cancelled`). Completed/cancelled tasks are never marked overdue. | Implemented |
| FR-06 | Task Management | Track field-level edits and deadline reschedules in `task_history` and increment `reschedule_count` when an existing deadline changes. | Implemented |
| FR-07 | Goal Management | Create, view, edit, and delete goals with title, description, optional target date, progress (0–100%), and status (`Active`/`Completed`/`On Hold`/`Cancelled`). | Implemented |
| FR-08 | Goal Management | Display visual progress bars, linked task counts, and linked task lists. Automatically sync `Active` goal to `Completed` at 100% progress (and progress to 100 when status set to `Completed` without explicit progress). | Implemented |
| FR-09 | Smart Prioritization | Deterministically score active tasks (0–100) using Priority (0–35), Deadline Urgency (0–40), Status (0–10), Duration Quick-Win (0–10), and Goal Link (0–5). Return score, category (`Critical`/`High`/`Medium`/`Low`), and transparent reason. | Implemented |
| FR-10 | Smart Prioritization | Exclude `Completed` and `Cancelled` tasks from active recommendations and guarantee identical scores for identical inputs and reference date. | Implemented |
| FR-11 | Daily Planner | Generate a non-overlapping schedule for a selected date, start time, available hours (0.5–16h), and break buffer (0–60m). Never schedule the same task twice and never exceed available hours. | Implemented |
| FR-12 | Daily Planner | Clearly list unscheduled tasks that could not fit and explain remaining time deficit. | Implemented |
| FR-13 | Daily Planner | Optionally request Ollama (`llama3.2:3b`) commentary while falling back gracefully if Ollama is offline. Never auto-modify saved tasks or deadlines. | Implemented |
| FR-14 | Missed Task Detection | Detect overdue tasks, missed past planned items, and repeatedly rescheduled tasks (`reschedule_count >= 2`). Show strictly recorded evidence, suggested next action, and optional user-confirmed reschedule/complete actions. | Implemented |
| FR-15 | AI Personal Assistant | Provide conversational chat via local Ollama HTTP API (`/api/chat`) with persistent sessions/messages in SQLite and configurable max chat history (`AI_MAX_CHAT_HISTORY_MESSAGES`). | Implemented |
| FR-16 | AI Personal Assistant | Retrieve compact, query-relevant SQLite context using record caps, description truncation, total character limits, and app-computed metrics. Label AI outputs clearly as suggestions (not saved). | Implemented |
| FR-17 | AI Availability | When Ollama is offline or the configured model is missing, show a clear banner with Retry button, avoid crashing, and keep all non-AI modules functional. | Implemented |
| FR-18 | Analytics | Calculate completion rate (excluding cancelled), daily completion vs created trend, weekly completion trend, open backlog trend, priority distribution, overdue-by-priority, and goal progress directly from SQLite. | Implemented |
| FR-19 | Activity History | Record chronological logs for task, goal, daily plan, and assistant actions with filtering by entity type, action, and max record count, plus field-level task history view. | Implemented |
| FR-20 | Settings & Validation | Inspect runtime configuration, test Ollama connection/models, apply session-scoped URL/model overrides, inspect DB path/size/table counts, and validate all inputs with Pydantic v2. | Implemented |
