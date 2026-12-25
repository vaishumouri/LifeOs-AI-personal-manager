# LifeOS Agent Instructions

- Read `BRD.md` and relevant documentation in `docs/` before changing behavior.
- The active target stack is React + JavaScript + Vite, Python + FastAPI, Pydantic, SQLite3, Ollama (`llama3.2:3b`), Pytest, and Vitest. This migration supersedes the original BRD's Streamlit stack; see `docs/SRS.md` for the recorded resolution.
- Keep React in `frontend/` and the REST API in `backend/app/`. Keep `app.py` and `src/` as the legacy Streamlit implementation until parity is verified.
- Validate API inputs and outputs with Pydantic. Use parameterized SQLite queries, enable foreign keys, and preserve existing database records.
- Keep the local login flow real: bcrypt password hashes, database-backed opaque sessions, and bearer-token protection for application data routes. Never add a decorative login form or put credentials in browser storage; only the session token may be stored in session storage.
- Dashboard values must come from persisted records. AI context must be bounded and grounded in saved data. AI suggestions must not edit tasks without explicit user action.
- Add tests for changed behavior. Mock Ollama in automated tests, run relevant checks, and record exact results in `docs/TEST_EXECUTION_REPORT.md` and `TASK_TRACKER.md`.
- Update docs when implementation changes. Report assumptions and unverified work. Ask before destructive actions, package installation, external downloads, or system changes.
