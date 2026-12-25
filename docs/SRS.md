# Software Requirements Specification — LifeOS

**Version:** 1.1 (migration update, 2026-12-24)

## 1. Purpose and scope

LifeOS is a local-first personal productivity manager for tasks, goals, planning, prioritization, AI assistance, productivity analytics, and activity history. The initial release is single-user and stores persistent data in SQLite.

## 2. Active target stack

| Layer | Technology |
|---|---|
| Frontend | React, JavaScript, Vite, CSS |
| Backend | Python, FastAPI |
| Validation | Pydantic |
| Database | SQLite3 through Python `sqlite3` |
| AI | Local Ollama, default `llama3.2:3b` |
| Tests | Pytest, Vitest, React Testing Library |

## 3. Functional requirements

- Present database-derived dashboard summaries, task and goal state, deadlines, and recent activity.
- Support task and goal CRUD, searching/filtering, deadlines, status, priority, durations, progress, and goal associations.
- Calculate deterministic task priorities and create time-bounded daily plan previews. Save a plan only after user confirmation.
- Detect overdue and missed tasks from saved records.
- Provide contextual AI chat using bounded application data and gracefully report Ollama unavailability.
- Report daily, weekly, and monthly productivity analytics and chronological activity.
- Preserve user data across restart and schema initialization.

## 4. Non-functional requirements

- Use parameterized SQLite queries and enable foreign-key enforcement on every connection.
- Validate requests and structured output with Pydantic.
- Keep SQLite initialization idempotent and non-destructive.
- Keep core productivity functions usable when Ollama is offline.
- Never fabricate saved records or automatically apply AI task/deadline changes.
- Keep React and FastAPI separated and document verified behavior and gaps.

## 5. Technology conflict resolution

The original BRD specifies Streamlit. The later user-authorized master prompt explicitly requests React + FastAPI migration and therefore supersedes that stack choice for the target application. The existing Streamlit application and data are retained while parity is incomplete. The backend defaults to `data/lifeos.db` so the existing SQLite records are shared. No migration completion claim is made; open items are in `TASK_TRACKER.md`.

## 6. Current implementation limitations

The migration has working API wiring, session authentication, and basic React views. Task/goal edit and filter parity, preference settings, logo source verification, API-level mocked Ollama coverage, and live browser-to-backend verification remain open. See `TASK_TRACKER.md` and `docs/TEST_EXECUTION_REPORT.md`.
