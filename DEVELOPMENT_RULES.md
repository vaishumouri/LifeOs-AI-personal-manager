# Development Rules – LifeOS

These rules apply to all human and AI contributors working on LifeOS.

## 1. Documentation & Source of Truth
- `BRD.md` is the authoritative source of business requirements.
- Before modifying a module, review `docs/FRD.md`, `docs/SYSTEM_ARCHITECTURE.md`, and `docs/DATABASE_DESIGN.md`.
- If two requirements conflict, prioritize `BRD.md` and the mandatory technology stack, then document the conflict and resolution in `TASK_TRACKER.md` or `docs/SRS.md`.

## 2. Approved Technology Stack
- **Migration target (authorized by newer user prompt):** React + JavaScript + Vite and Python + FastAPI under `frontend/` and `backend/`. This supersedes the original Streamlit restriction for target migration work; preserve Streamlit until parity is verified and see `docs/SRS.md`.
- **Language:** Python (3.12+ recommended)
- **Frontend:** Streamlit
- **Backend / Business Logic:** Modular Python packages under `src/services/`
- **Validation:** Pydantic v2 (`src/schemas/`)
- **Database:** SQLite3 (`src/database/`)
- **AI Runtime & Model:** Ollama HTTP API with `llama3.2:3b` default (`src/ai/`)
- **Testing:** Pytest (`tests/`)
- **Version Control:** Git

Do **not** add Angular, PostgreSQL, MongoDB, SQLAlchemy, LangChain, or cloud LLM APIs. FastAPI and React are approved only for the user-requested migration.

## 3. Coding Standards
- Follow PEP 8 naming and clean, readable, beginner-friendly Python code.
- Use type hints and clear docstrings on public classes and functions.
- Keep `app.py` minimal — only initialization, navigation, and routing to page render functions.
- Never put SQL queries inside Streamlit page modules or `app.py`.
- Always use `pathlib.Path` for file paths to ensure Windows compatibility.
- Log technical errors using `src/logging_config.py`; never expose raw tracebacks to end users.

## 4. Database & Security Rules
- Always enable `PRAGMA foreign_keys = ON` on every SQLite connection.
- Always use parameterized SQL (`?` placeholders). Never interpolate user input into SQL strings.
- Wrap multi-step writes in transactions with commit/rollback handling.
- Database initialization must be idempotent (`CREATE TABLE IF NOT EXISTS`) and never drop or erase existing data.
- Never commit `.env`, SQLite `.db` files with personal data, virtual environments, or logs.

## 5. AI & Safety Rules
- Never hardcode secrets or API keys.
- Use Ollama's local HTTP API configured via `OLLAMA_BASE_URL` and `OLLAMA_MODEL`.
- Retrieve only relevant, bounded context from SQLite; never dump the whole database to the LLM.
- Enforce configurable limits on record counts, description lengths, total context characters, and chat history length.
- Clearly distinguish AI suggestions from saved application records.
- Never auto-modify tasks, statuses, or deadlines without explicit user confirmation.
- If Ollama is unreachable, show a helpful message with a retry button and keep all non-AI features working.

## 6. Testing & Verification Rules
- Every service, schema, database repository, prioritization rule, planner, analytics calculation, and AI client path must have automated Pytest coverage.
- Mock Ollama HTTP requests in tests so CI/local testing does not require a running Ollama server.
- Run `pytest` after changes and never claim tests passed unless actually executed.
