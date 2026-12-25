# Technical Documentation – LifeOS

**Version:** 1.0

## 1. Configuration (`config.py`)
Settings are loaded via `load_config()` from environment variables and an optional `.env` file using `python-dotenv` (with safe fallback if absent).

| Variable | Default | Purpose |
|---|---|---|
| `APP_NAME` | `LifeOS` | Display title |
| `APP_ENV` | `development` | Runtime mode |
| `LOG_LEVEL` | `INFO` | Logging verbosity |
| `DATABASE_PATH` | `data/lifeos.db` | SQLite database path (relative to root or absolute) |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Local Ollama server URL |
| `OLLAMA_MODEL` | `llama3.2:3b` | Default Ollama model |
| `OLLAMA_TIMEOUT_SECONDS` | `60` | Request timeout for `/api/chat` |
| `AI_MAX_CONTEXT_TASKS` | `15` | Max prioritized/missed tasks included in prompt |
| `AI_MAX_CONTEXT_GOALS` | `10` | Max goals included in prompt |
| `AI_MAX_CONTEXT_ACTIVITIES` | `10` | Max recent activity rows included in prompt |
| `AI_MAX_DESCRIPTION_CHARS` | `200` | Truncation limit per task/goal/activity text |
| `AI_MAX_CHAT_HISTORY_MESSAGES` | `10` | Max historical messages sent to Ollama |
| `AI_MAX_CONTEXT_CHARS` | `6000` | Hard cap on assembled SQLite context string |

## 2. Deterministic Smart Prioritization Formula
Active tasks (`Pending` and `In Progress`) receive a score from `0` to `100`:
- **Priority (0–35):** High = `35`, Medium = `22`, Low = `10`
- **Deadline Urgency (0–40):** Overdue = `40`, Today = `36`, Tomorrow = `30`, 2–3 days = `24`, 4–7 days = `16`, 8–14 days = `10`, >14 days = `5`, No deadline = `6`
- **Status (0–10):** In Progress = `10`, Pending = `4`
- **Goal Alignment (0–5):** Linked to goal = `5`, Standalone = `0`
- **Duration Quick-Win (0–10):** ≤15m = `10`, ≤30m = `8`, ≤60m = `6`, ≤120m = `4`, >120m = `2`

Categories: `>=75` **Critical**, `>=55` **High**, `>=35` **Medium**, `<35` **Low**.  
Tie-breaking order: highest score → earliest deadline → shorter duration → lowest `task_id`.

## 3. Error Handling & Logging
- Custom exceptions in `src/exceptions.py`: `LifeOSError`, `ValidationError`, `NotFoundError`, `DatabaseError`, `ConstraintViolationError`, `OllamaError`, `OllamaConnectionError`, `OllamaModelUnavailableError`, `OllamaResponseError`.
- `src/logging_config.py` writes structured logs to console and `logs/lifeos.log` without duplicating handlers across Streamlit reruns.
- Streamlit pages catch Pydantic and domain errors cleanly and never expose raw tracebacks to users.

## 4. Prompt Templates (`templates/`)
- `templates/assistant_system_prompt_template.txt` — Strict grounding rules & context slots for conversational assistant.
- `templates/daily_plan_prompt_template.txt` — Concise commentary prompt for optional daily planner notes.
- `templates/task_template.json` & `templates/goal_template.json` — Reusable JSON payload examples.

## 5. Dependency Wiring
`src/container.py::build_services()` performs idempotent database initialization and returns a `ServiceContainer` wiring repositories, services, `OllamaClient`, `ContextBuilder`, and `AssistantService`.
