# System Architecture – LifeOS

**Version:** 1.0

## 1. Architectural Pattern
LifeOS uses a **layered modular Python architecture** with strict separation of concerns:

1. **Presentation Layer (`app.py`, `src/ui/`)**: Streamlit entry point, CSS theme, reusable UI widgets, and 8 multipage views. Contains zero raw SQL.
2. **Validation Layer (`src/schemas/`)**: Pydantic v2 input/output models enforcing types, string lengths, enums, ISO dates, durations, and progress ranges.
3. **Service / Business Logic Layer (`src/services/`)**: Pure Python domain logic (`TaskService`, `GoalService`, `PrioritizationService`, `PlannerService`, `MissedTaskService`, `AnalyticsService`, `DashboardService`, `ActivityService`).
4. **AI Integration Layer (`src/ai/`)**: Local HTTP client (`OllamaClient`), bounded SQLite retriever (`ContextBuilder`), and chat orchestrator (`AssistantService`).
5. **Data Access Layer (`src/database/`)**: Connection/transaction manager (`DatabaseManager`), idempotent schema initializer (`init_db.py`), and parameterized SQL repositories (`repositories.py`).
6. **Cross-Cutting Infrastructure**: `config.py`, `src/container.py` (dependency injection bundle), `src/exceptions.py`, and `src/logging_config.py`.

## 2. Architecture Diagram

```mermaid
flowchart TD
    User["User (Web Browser)"] --> Streamlit["Streamlit UI (app.py + src/ui/pages/*)"]
    Streamlit --> Container["ServiceContainer (src/container.py)"]
    Container --> Services["Business Services (src/services/*)"]
    Container --> AI["AI Layer (src/ai/*)"]
    Services --> Schemas["Pydantic Schemas (src/schemas/*)"]
    AI --> Services
    Services --> Repos["Repositories (src/database/repositories.py)"]
    AI --> Repos
    Repos --> DB["SQLite3 (data/lifeos.db)"]
    AI --> Ollama["Local Ollama HTTP API (llama3.2:3b)"]
    Config["config.py + .env"] --> Container
    Config --> DB
    Config --> Ollama
```

## 4. React + FastAPI Migration Architecture

The newer user request changes the target UI/API stack. The Streamlit architecture above describes the preserved legacy app; it is not the target for new UI work. The migration currently has `frontend/src/` (React/Vite), `backend/app/main.py` (FastAPI/OpenAPI), and `backend/app/services/` (modular services). The API and Streamlit app share the existing SQLite file at `data/lifeos.db` by default. Startup remains non-destructive and enables foreign keys per connection.

```mermaid
flowchart LR
  Browser[React + Vite] -->|JSON REST| API[FastAPI]
  API --> Schemas[Pydantic schemas]
  API --> Services[Business services]
  Services --> Repos[Parameterized sqlite3 repositories]
  Repos --> DB[(data/lifeos.db)]
  API -->|bounded local context| Ollama[Ollama /api/chat]
```

Migration status and incomplete parity are tracked in `TASK_TRACKER.md`. No claim of full migration completion is made until browser and API verification passes.

## 3. Key Design Decisions
- **Thin Entry Point (`app.py`)**: Only configures page layout, injects CSS, wires `ServiceContainer`, renders sidebar navigation, and dispatches to the active page renderer.
- **No Unnecessary Backend Server**: Streamlit communicates directly with modular Python services in-process, satisfying the mandatory stack without FastAPI overhead.
- **Deterministic Core + Optional AI**: Overdue detection, smart prioritization, daily schedule packing, missed task detection, and analytics are 100% deterministic Python. Ollama enriches natural-language Q&A and optional planner commentary.
- **Testability**: `build_services(db_path=..., config=...)` allows isolated temporary SQLite databases in Pytest and seamless HTTP mocking of `requests`.
