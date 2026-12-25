# Data Flow Diagrams – LifeOS

**Version:** 1.0

## 1. Core Application Data Flow

```mermaid
flowchart LR
    User["User"] -->|"Forms & Filters"| UI["Streamlit UI Pages"]
    UI -->|"Pydantic Models"| Services["Business Services"]
    Services -->|"Parameterized SQL"| SQLite[("SQLite3 Database")]
    SQLite -->|"Rows"| Services
    Services -->|"Computed KPIs / Responses"| UI
    Services -->|"Audit Events"| ActivityLog[("activity_logs & task_history")]
```

## 2. AI Assistant Context-Aware Flow

```mermaid
flowchart LR
    Q["User Question"] --> AS["AssistantService"]
    AS --> CB["ContextBuilder"]
    CB -->|"Read bounded metrics, tasks, goals, plan, analytics"| DB[("SQLite3")]
    DB -->|"Relevant records only"| CB
    CB -->|"Compact Context + Summary"| AS
    AS -->|"Load recent history (limit)"| DB
    AS -->|"POST /api/chat"| Ollama["Ollama (llama3.2:3b)"]
    Ollama -->|"Response (or Error)"| AS
    AS -->|"Persist messages + log query"| DB
    AS -->|"Suggestion Banner + Reply"| UI["AI Assistant Page"]
```

## 3. Daily Planning Flow

```mermaid
flowchart LR
    Req["Date, Start Time, Hours, Buffer"] --> PS["PlannerService"]
    PS --> TS["TaskService (Active Tasks)"]
    TS --> PR["PrioritizationService (0-100 Score)"]
    PR --> Pack["Time-Budget Packer (No Duplicates)"]
    Pack -->|"Scheduled + Unscheduled"| Opt{"AI Notes Enabled?"}
    Opt -->|"Yes"| Ollama["Ollama Commentary"]
    Opt -->|"No / Offline Fallback"| Save["Save to daily_plans & daily_plan_items"]
    Ollama --> Save
    Save --> UI["Display Plan (No Auto Task Edits)"]
```
