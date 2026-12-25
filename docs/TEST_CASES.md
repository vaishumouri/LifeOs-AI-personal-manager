# Test Cases – LifeOS

**Version:** 1.0

| ID | File | Test Case | Expected Result | Status |
|---|---|---|---|---|
| TC-01 | `test_schemas.py` | `test_task_create_valid_and_trimmed` | Trims whitespace and parses enums & ISO date | PASS |
| TC-02 | `test_schemas.py` | `test_task_create_rejects_blank_title` | Raises `ValidationError` | PASS |
| TC-03 | `test_schemas.py` | `test_task_create_rejects_invalid_priority_and_status` | Rejects unknown enums | PASS |
| TC-04 | `test_schemas.py` | `test_task_create_rejects_invalid_deadline_and_duration` | Rejects invalid date format and duration outside 5–1440 | PASS |
| TC-05 | `test_schemas.py` | `test_task_create_rejects_overlong_title` | Rejects >150 chars | PASS |
| TC-06 | `test_schemas.py` | `test_task_update_partial_allows_optional_fields` | Supports partial updates & `clear_deadline` | PASS |
| TC-07 | `test_schemas.py` | `test_goal_progress_must_stay_between_0_and_100` | Allows 0/100; rejects -1, 101, 150 | PASS |
| TC-08 | `test_schemas.py` | `test_goal_rejects_invalid_target_date_and_status` | Rejects bad date/status; accepts valid | PASS |
| TC-09 | `test_schemas.py` | `test_daily_plan_request_validation` | Normalizes `HH:MM`; rejects bad date, time, or hours | PASS |
| TC-10 | `test_schemas.py` | `test_assistant_chat_request_rejects_blank` | Rejects whitespace-only prompts | PASS |
| TC-11 | `test_database.py` | `test_initialize_database_creates_all_tables` | All 8 relational tables created | PASS |
| TC-12 | `test_database.py` | `test_reinitializing_database_preserves_existing_data` | Data survives repeated `initialize_database()` calls | PASS |
| TC-13 | `test_database.py` | `test_foreign_key_enforcement_and_check_constraints` | Rejects invalid `goal_id` FK and progress >100 | PASS |
| TC-14 | `test_database.py` | `test_daily_plan_prevents_duplicate_task_entries` | Unique partial index blocks duplicate task in same plan | PASS |
| TC-15 | `test_database.py` | `test_activity_logging_and_goal_on_delete_set_null` | Deleting goal sets `task.goal_id=NULL`; logs metadata | PASS |
| TC-16 | `test_task_service.py` | `test_task_crud_search_filter_and_overdue` | Full CRUD, search/filter, Completed/Cancelled never overdue, reschedule counter, history | PASS |
| TC-17 | `test_task_service.py` | `test_task_rejects_missing_goal_id` | Raises domain `ValidationError` | PASS |
| TC-18 | `test_task_service.py` | `test_goal_crud_and_progress_completion_sync` | Linked counts accurate; 100% progress auto-completes Active goal | PASS |
| TC-19 | `test_prioritization.py` | `test_prioritization_is_deterministic_and_excludes_inactive` | Identical scores across runs; excludes Completed/Cancelled | PASS |
| TC-20 | `test_planner.py` | `test_planner_respects_available_hours_and_never_mutates_tasks` | Fits within budget with buffers; reports deferred tasks; original tasks unchanged | PASS |
| TC-21 | `test_missed_tasks.py` | `test_missed_task_detection_identifies_overdue_missed_plan_and_reschedules` | Detects overdue, missed past plan, reschedule >=2; excludes Completed | PASS |
| TC-22 | `test_analytics.py` | `test_analytics_computes_accurate_rates_and_distributions` | Excludes cancelled from rate denominator; accurate trends & distributions | PASS |
| TC-23 | `test_ai_client.py` | `test_health_check_connected_and_model_present` | Returns `is_available=True`, `model_available=True` | PASS |
| TC-24 | `test_ai_client.py` | `test_health_check_model_missing` | Reports missing model with `ollama pull` guidance | PASS |
| TC-25 | `test_ai_client.py` | `test_health_check_connection_failure_is_graceful` | Returns offline status without raising | PASS |
| TC-26 | `test_ai_client.py` | `test_chat_success_and_error_handling` | Handles success, timeout, 404, bad schema, invalid JSON, empty content | PASS |
| TC-27 | `test_context_and_assistant.py` | `test_context_builder_enforces_record_and_char_limits` | Enforces max chars, max tasks, max goals, relevance filtering | PASS |
| TC-28 | `test_context_and_assistant.py` | `test_assistant_persists_session_and_bounds_history` | Bounds LLM history; saves full chat session & activity logs | PASS |
| TC-29 | `test_integration.py` | `test_full_lifeos_workflow_end_to_end` | Full Goal → Task → Dashboard → Plan → Complete → AI Context → Activity flow | PASS |
