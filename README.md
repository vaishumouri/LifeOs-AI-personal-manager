# LifeOS – AI-Powered Personal Life Manager

LifeOS is a local-first productivity manager. The repository contains a working Streamlit application and a React + FastAPI migration in progress. The migration uses modular Python services and SQLite; it does not delete Streamlit code or reset the database.

## Migration status

FastAPI routes and a Vite interface are present. Task and goal services, dashboard, deterministic prioritization and planning, analytics, activity, and local Ollama chat have API/UI wiring. The app includes first-run account setup, password-hashed login, database-backed sessions, protected API routes, and a persistent light/dark toggle. Full parity for task/goal edit/filter/settings workflows remains incomplete. See `TASK_TRACKER.md` for verified status. The supplied mark is used with a text wordmark; its local asset source has not been independently verified.

## Stack

- React, JavaScript, Vite, CSS
- Python, FastAPI, Pydantic
- SQLite3 via Python `sqlite3`
- Ollama, default model `llama3.2:3b`
- Pytest and Vitest + React Testing Library

The original Streamlit stack remains available during migration. The resolution is recorded in `docs/SRS.md`.

## Windows setup

Install Python 3.12+, Node.js, and npm. Package installation requires approval in this workspace. From PowerShell at the project root:

```powershell
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
Set-Location frontend
npm install
Set-Location ..
```

Configure `.env` as needed. `DATABASE_PATH=data/lifeos.db` keeps the existing Streamlit database as the migration source. Initialization uses `CREATE TABLE IF NOT EXISTS` and does not replace existing records.

Optional local AI setup:

```powershell
ollama pull llama3.2:3b
```

Ollama is optional; task, goal, planner, and analytics endpoints do not require it.

## Run

Open two PowerShell terminals in the project root.

Backend:

```powershell
python -m uvicorn app.main:app --app-dir backend --reload
```

Frontend:

```powershell
Set-Location frontend
npm run dev
```

Open the Vite URL printed in the frontend terminal. FastAPI docs are at `http://127.0.0.1:8000/docs`.

## Tests

```powershell
python -m pytest -q
Set-Location frontend
npm test
npm run build
```

Legacy tests are under `tests/`; migration API tests are under `backend/tests/`, and React tests are under `frontend/src/`.

## Architecture and docs

`backend/app/` contains the FastAPI entry point, schemas, SQLite access, and services. `frontend/src/` contains the React app and API client. `src/` and `app.py` are the preserved Streamlit implementation. SQLite connections enable foreign keys.

See `docs/SYSTEM_ARCHITECTURE.md`, `docs/API_ENDPOINTS.md`, `docs/DATABASE_DESIGN.md`, `docs/USER_MANUAL.md`, `docs/TESTING_STRATEGY.md`, and `TASK_TRACKER.md`.
