# Folder Structure – LifeOS

```text
LifeOS_AI_Personal_Manager/
├── AGENTS.md                        # Persistent AI agent project rules
├── BRD.md                           # Authoritative Business Requirements Document (original)
├── DEVELOPMENT_RULES.md             # Engineering, SQLite, AI safety, and testing rules
├── TASK_TRACKER.md                  # Milestone and delivery checklist
├── README.md                        # Project overview, setup, usage, troubleshooting
├── requirements.txt                 # Approved Python package dependencies
├── .env.example                     # Example environment variables (no secrets)
├── .gitignore                       # Excludes .env, SQLite .db files, logs, caches, venv
├── config.py                        # Environment-based AppConfig loader
├── app.py                           # Thin Streamlit entry point & sidebar router
├── docs/                            # Complete project documentation suite
│   ├── FRD.md
│   ├── SRS.md
│   ├── USE_CASES.md
│   ├── SYSTEM_ARCHITECTURE.md
│   ├── DATABASE_DESIGN.md
│   ├── API_ENDPOINTS.md
│   ├── DATA_FLOW_DIAGRAM.md
│   ├── TESTING_STRATEGY.md
│   ├── TEST_CASES.md
│   ├── TEST_EXECUTION_REPORT.md
│   ├── REQUIREMENTS_TRACEABILITY_MATRIX.md
│   ├── USER_MANUAL.md
│   ├── TECHNICAL_DOCUMENTATION.md
│   ├── ANTIGRAVITY_WORKFLOW.md
│   └── FOLDER_STRUCTURE.md
├── templates/                       # Reusable JSON payload & LLM prompt templates
│   ├── task_template.json
│   ├── goal_template.json
│   ├── daily_plan_prompt_template.txt
│   └── assistant_system_prompt_template.txt
├── src/
│   ├── __init__.py
│   ├── container.py                 # Dependency injection bundle (build_services)
│   ├── exceptions.py                # Custom LifeOS & Ollama exception hierarchy
│   ├── logging_config.py            # Console + file logging setup (logs/lifeos.log)
│   ├── schemas/                     # Pydantic v2 validation models
│   │   ├── __init__.py
│   │   ├── task.py
│   │   ├── goal.py
│   │   ├── planner.py
│   │   ├── assistant.py
│   │   └── analytics.py
│   ├── database/                    # SQLite3 connection, init, and repositories
│   │   ├── __init__.py
│   │   ├── connection.py
│   │   ├── init_db.py
│   │   └── repositories.py
│   ├── services/                    # Modular Python business logic
│   │   ├── __init__.py
│   │   ├── activity_service.py
│   │   ├── goal_service.py
│   │   ├── task_service.py
│   │   ├── prioritization_service.py
│   │   ├── missed_task_service.py
│   │   ├── planner_service.py
│   │   ├── analytics_service.py
│   │   └── dashboard_service.py
│   ├── ai/                          # Local Ollama HTTP integration
│   │   ├── __init__.py
│   │   ├── ollama_client.py
│   │   ├── context_builder.py
│   │   └── assistant_service.py
│   └── ui/                          # Streamlit presentation layer
│       ├── __init__.py
│       ├── theme.py                 # Custom CSS styling
│       ├── components.py            # Reusable KPI cards, badges, empty states, errors
│       └── pages/
│           ├── __init__.py
│           ├── dashboard.py
│           ├── tasks.py
│           ├── goals.py
│           ├── planner.py
│           ├── assistant.py
│           ├── analytics.py
│           ├── activity.py
│           └── settings.py
└── tests/                           # Isolated Pytest automated test suite
    ├── __init__.py
    ├── conftest.py
    ├── test_schemas.py
    ├── test_database.py
    ├── test_task_service.py
    ├── test_prioritization.py
    ├── test_planner.py
    ├── test_missed_tasks.py
    ├── test_analytics.py
    ├── test_ai_client.py
    ├── test_context_and_assistant.py
    └── test_integration.py
```

*Note:* Runtime folders `data/` (`lifeos.db`) and `logs/` (`lifeos.log`) are created automatically on startup and ignored by Git.
