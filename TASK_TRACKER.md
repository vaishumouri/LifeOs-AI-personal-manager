# LifeOS Migration Task Tracker

## Migration decision

The user-authorized React + FastAPI prompt supersedes the repository's original Streamlit-only technology rule for the target application. The original Streamlit app and its SQLite data are retained while parity is incomplete. Backend default database path is `data/lifeos.db`, matching the existing app. The `data/lifeos.db` and `database/lifeos.db` files were observed with identical SHA-256 hashes during inspection.

| Phase | Milestone | Status | Notes |
|---|---|---|---|
| Inspect | Read prompt, BRD, FRD, architecture, database design, rules, tracker, and major docs | Done | Existing Streamlit app/services/tests preserved. |
| Architecture | Resolve Streamlit vs React + FastAPI conflict | Done | Migration stack takes precedence per newer user request; see `docs/SRS.md`. |
| Backend | Add FastAPI app and CRUD/dashboard/planner/analytics/activity/prioritization routes | Implemented, unverified | Routes reuse existing modular backend services. API tests added under `backend/tests/`. |
| Backend | Add Ollama status/chat endpoints with bounded saved context | Implemented, unverified | Local HTTP calls only; offline response uses HTTP 503. Automated mock coverage still needed. |
| Data | Point backend at existing `data/lifeos.db` | Done | Idempotent initialization, no data deletion. |
| Frontend | Add Vite React app, navigation, dashboard, tasks, goals, priorities, planner, chat, analytics, activity, settings, login, theme | Done (upgraded) | Modularized `frontend/src/` into components/pages/utils, removed all UTF-8 mojibake, replaced Unicode glyphs with inline SVG icons, redesigned light/dark UI and login screen, added Recharts visualizations, full task/goal CRUD modals & filters, planner controls & saved plans, AI conversation history & starter prompts, and activity search/filtering. |
| Security | Hash passwords, persist sessions, protect API routes, change credentials | Implemented, verified | First-run registration is locked after one account; API tests cover anonymous denial, login failure, email/password updates, and logout invalidation. |
| Branding | Add supplied MOURI Tech mark and independent project disclaimer | Partial | Fixed unreadable dark-on-dark sidebar wordmark and rendered `BrandLockup` with crisp contrast on both dark and light surfaces. Exact full wordmark image provenance is still unverified. |
| Testing | Add FastAPI and React tests | Verified | Full Pytest suite: **35 passed** (includes mocked Ollama & goals/prioritization); Vitest: **4 passed**; Vite build passed. Exact commands/results in `docs/TEST_EXECUTION_REPORT.md`. |
| Dependencies | Install frontend packages | Done | Existing `frontend/node_modules` (including `recharts`) used without installing new packages. |
| Verification | Run backend tests, frontend tests, and production build | Verified | All 35 Python tests, 4 React tests, Vite production build, and mojibake encoding scan passed with exit code 0. |
| Docs | Update README, AGENTS, tracker, architecture/API/user/testing/SRS docs | Partial | Core migration docs updated; some existing detailed docs still describe only legacy behavior. |

## Known limitations

- Full task and goal edit/filter parity and user preference settings are incomplete.
- Task editing is limited in the current UI; full CRUD and filters are not yet at parity.
- Goal editing/deletion and settings preferences are incomplete.
- The currently used mark is from the pre-existing local PNG; it should be replaced with the exact full-resolution supplied logo file if its full image is available as a project asset.
- No frontend or backend test result is claimed yet for this migration.
