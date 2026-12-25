# Testing Strategy – LifeOS

**Version:** 1.0  
**Test Framework:** Pytest (`pytest 9.2.0` on Python 3.12.9)

## 1. Objectives
- Verify Pydantic validation rejects malformed, blank, or out-of-range inputs.
- Confirm SQLite schema initialization is idempotent, preserves existing data, enforces foreign keys and constraints, and persists records across restarts.
- Validate deterministic business logic for tasks, goals, overdue detection, smart prioritization, daily planning, missed task detection, and analytics.
- Verify Ollama client error handling and bounded SQLite context retrieval without requiring a live Ollama service.
- Exercise full end-to-end workflows across all backend layers.

## 2. Test Isolation Strategy
- Every test uses a Pytest `tmp_path` fixture via `tests/conftest.py` (`test_config` and `services`).
- Tests never touch or pollute the user's personal database (`data/lifeos.db`).
- HTTP calls to Ollama are mocked using `unittest.mock.patch` on `requests.get` / `requests.post` / `ollama_client.chat`.

## 3. Test Categories
| Category | Files | Scope |
|---|---|---|
| Unit – Schemas | `tests/test_schemas.py` | Pydantic validation rules for tasks, goals, planner, assistant |
| Database | `tests/test_database.py` | Table creation, persistence on restart, FK & CHECK constraints, unique plan task, activity log |
| Unit – Services | `tests/test_task_service.py`, `tests/test_prioritization.py`, `tests/test_planner.py`, `tests/test_missed_tasks.py`, `tests/test_analytics.py` | Domain logic, scoring consistency, schedule packing, missed task evidence, analytics |
| AI / Mocked HTTP | `tests/test_ai_client.py`, `tests/test_context_and_assistant.py` | Ollama `/api/tags` & `/api/chat`, offline/missing model/bad JSON errors, bounded context, chat history |
| Integration | `tests/test_integration.py` | Goal → Task → Dashboard → Daily Plan → Complete → AI Context → Activity Log |
| Static UI Check | `py_compile` | Syntax verification of `app.py` and all Streamlit pages |

## 5. React + FastAPI migration checks

The migration adds `backend/tests/test_api.py` for health, CRUD, validation, not-found, dashboard, and planner API behavior, plus `frontend/src/App.test.jsx` for dashboard rendering/navigation and API error states. Frontend packages are not installed yet and migration tests have not been executed. After installation approval, run `python -m pytest -q` from the project root, then `npm test` and `npm run build` from `frontend/`; record actual results in `docs/TEST_EXECUTION_REPORT.md`.
