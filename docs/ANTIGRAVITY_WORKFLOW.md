# Antigravity Development Workflow – LifeOS

This document outlines the phased workflow followed to build and maintain LifeOS with Google Antigravity.

## Phase 1: Inspect & Analyze
1. Inspect workspace files and read `BRD.md`.
2. Read `AGENTS.md` and `DEVELOPMENT_RULES.md`.
3. Align every requirement to the mandatory stack (Python, Streamlit, Pydantic, SQLite3, Ollama `llama3.2:3b`, Pytest, Git).

## Phase 2: Architecture, Config & Database
1. Define configuration via `config.py` and `.env.example`.
2. Create Pydantic schemas under `src/schemas/`.
3. Implement idempotent SQLite schema (`src/database/init_db.py`) with `PRAGMA foreign_keys = ON`.
4. Build parameterized repositories (`src/database/repositories.py`).

## Phase 3: Core Business Services
1. Implement `ActivityService`, `GoalService`, `TaskService`, `PrioritizationService`, `MissedTaskService`, `PlannerService`, `AnalyticsService`, and `DashboardService`.
2. Wire dependencies in `src/container.py`.

## Phase 4: Local AI Integration
1. Build `OllamaClient` (`src/ai/ollama_client.py`) using `/api/tags` and `/api/chat`.
2. Build bounded `ContextBuilder` (`src/ai/context_builder.py`).
3. Build `AssistantService` (`src/ai/assistant_service.py`) with persistent SQLite chat sessions and strict grounding templates.

## Phase 5: Streamlit Frontend
1. Apply clean SaaS theme (`src/ui/theme.py`) and reusable widgets (`src/ui/components.py`).
2. Implement 8 multipage views under `src/ui/pages/` wired via thin `app.py`.

## Phase 6: Automated Verification
1. Write isolated Pytest suites covering schemas, DB constraints, services, mocked Ollama HTTP paths, context limits, and full integration flows.
2. Execute `pytest -v` and `py_compile` across UI modules; fix issues and record exact results in `docs/TEST_EXECUTION_REPORT.md`.

## Phase 7: Documentation & Maintenance
1. Keep `README.md`, `TASK_TRACKER.md`, `docs/REQUIREMENTS_TRACEABILITY_MATRIX.md`, and `docs/TEST_EXECUTION_REPORT.md` synchronized with actual code.
2. Follow the permission policy before installing packages, downloading models, or touching external files.
