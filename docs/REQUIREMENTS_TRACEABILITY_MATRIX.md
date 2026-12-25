# Requirements Traceability Matrix – LifeOS

> Existing mappings below target the Streamlit version. Migration mappings and remaining verification are tracked in `TASK_TRACKER.md`; backend routes are in `backend/app/main.py` and UI/API wiring is in `frontend/src/App.jsx`.

**Version:** 1.0  
**Trace Chain:** Business Requirements (`BRD.md`) → Functional Requirements (`FRD.md`) → Modules → Implementation Files → Automated Test Cases

| BRD ID | Business Requirement | FRD ID | Module | Implementation | Test Cases |
|---|---|---|---|---|---|
| BR-01 | Dashboard Management | FR-01, FR-02 | Dashboard | `src/services/dashboard_service.py`, `src/ui/pages/dashboard.py` | TC-29 |
| BR-02 | Task Management | FR-03, FR-04, FR-05, FR-06 | Task Management | `src/schemas/task.py`, `src/database/repositories.py`, `src/services/task_service.py`, `src/ui/pages/tasks.py` | TC-01–TC-06, TC-16, TC-17, TC-29 |
| BR-03 | Goal Management | FR-07, FR-08 | Goal Management | `src/schemas/goal.py`, `src/services/goal_service.py`, `src/ui/pages/goals.py` | TC-07, TC-08, TC-15, TC-18, TC-29 |
| BR-04 | Intelligent Task Prioritization | FR-09, FR-10 | Smart Prioritization | `src/services/prioritization_service.py`, `src/ui/pages/tasks.py` | TC-19, TC-29 |
| BR-05 | AI Daily Planner | FR-11, FR-12, FR-13 | Daily Planner | `src/schemas/planner.py`, `src/services/planner_service.py`, `src/ui/pages/planner.py` | TC-09, TC-14, TC-20, TC-29 |
| BR-06 | Missed Task Detection | FR-14 | Missed Task Detection | `src/services/missed_task_service.py`, `src/ui/pages/planner.py` | TC-21 |
| BR-07 | AI Personal Assistant | FR-15, FR-16, FR-17 | AI Assistant | `src/ai/ollama_client.py`, `src/ai/context_builder.py`, `src/ai/assistant_service.py`, `src/ui/pages/assistant.py` | TC-10, TC-23–TC-28, TC-29 |
| BR-08 | Productivity Analytics | FR-18 | Productivity Analytics | `src/services/analytics_service.py`, `src/ui/pages/analytics.py` | TC-22, TC-29 |
| BR-09 | Activity History | FR-19 | Activity History | `src/services/activity_service.py`, `src/ui/pages/activity.py` | TC-15, TC-16, TC-28, TC-29 |
| BR-10 | Data Persistence | FR-20 | Database & Config | `config.py`, `src/database/connection.py`, `src/database/init_db.py`, `src/ui/pages/settings.py` | TC-11–TC-15 |
| NFR-01..NFR-10 | Non-Functional Requirements | FR-20 | Cross-Cutting | `src/exceptions.py`, `src/logging_config.py`, `src/schemas/*`, `docs/*` | TC-01–TC-29 |
