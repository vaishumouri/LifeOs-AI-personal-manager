# User Manual – LifeOS

> Migration note: the instructions below describe the original Streamlit app. A React + FastAPI interface is being added; see the migration section at the end and `TASK_TRACKER.md` for current limitations.

Welcome to **LifeOS – AI-Powered Personal Life Manager**.

## 1. Getting Started
1. Start the application from the project folder:
   ```powershell
   & "C:\Users\vaishnaviv\AppData\Local\Programs\Python\Python312\python.exe" -m streamlit run app.py
   ```
   *(Or `streamlit run app.py` if Python 3.12 is your active environment.)*
2. Open the local URL shown in your terminal (typically `http://localhost:8501`).
3. On first launch, LifeOS automatically creates `data/lifeos.db`. No manual database setup is required.

## 2. Using Each Page

## 3. React + FastAPI migration preview

Start the backend from the project root with `python -m uvicorn app.main:app --app-dir backend --reload`, then start the frontend with `Set-Location frontend; npm run dev`. Open the Vite URL printed by the terminal. On first launch, create the single local account; later launches show sign-in. Passwords are bcrypt-hashed, sessions are database-backed, and protected APIs require a bearer session. Use the header control to switch between light and dark appearance; the preference persists in local storage. Full task/goal edit and filter parity is still in progress.

### 📊 Dashboard
Displays live KPIs (Total, Completed, Pending, In Progress, Overdue, Active Goals, Goal Completion %, Daily Productivity %), overdue alerts, Today's Tasks, Upcoming Deadlines, Weekly Productivity, Status & Priority charts, Top Priorities, and Recent Activity.

### ✅ My Tasks
- **Add New Task**: Enter title, description, priority (`Low`/`Medium`/`High`), status, optional deadline, estimated duration (minutes), and optional goal link.
- **Manage Tasks**: Search and filter by status, priority, goal, or overdue-only. Use **✓ Done** and **▶ Start** for quick updates. Expand **Edit or Delete** to reschedule (with optional reason) or permanently delete (confirmation checkbox required).
- **Smart Prioritization**: View ranked active tasks with transparent 0–100 scores, categories, and reasons.

### 🎯 My Goals
Create goals with target dates and 0–100% progress sliders. Visual progress bars show completion, and expanding **Linked Tasks** displays tasks connected to each goal.

### 🗓 Daily Planner
- **Generate Daily Plan**: Pick a date, start time, available hours, and break buffer. Optionally enable Ollama AI commentary. Plans fit within your time budget and clearly list tasks that could not fit.
- **Missed Task Detection**: View overdue deadlines, missed past plan items, and repeatedly rescheduled tasks with factual evidence. Use **Confirm Manual Action** to reschedule or complete — nothing changes automatically.
- **Saved Plans**: Browse, reopen, or delete previously saved daily plans.

### 🤖 AI Assistant
1. Check the live Ollama status banner at the top. If offline, click **Retry Connection** once Ollama is running (all non-AI pages continue working).
2. Click any quick-prompt chip or type your own question (e.g., *"Which tasks are overdue?"* or *"How is my productivity this week?"*).
3. Review the `"AI Response / Suggestion (not saved as edits)"` notice and context summary under each reply.

### 📈 Productivity Analytics
Pick Daily (7/14/30 days) and Weekly (4/6/8/12 weeks) windows to inspect completion trends, open backlog area chart, priority distribution, overdue-by-priority, and goal progress bars.

### 🕒 Activity History
Filter application logs by entity type, action, and max record count, or open the **Task Change & Reschedule History** tab for field-level edit records.

### ⚙️ Settings
Inspect `.env` defaults, test Ollama connectivity, list installed models, apply temporary session URL/model overrides, and verify SQLite table counts and foreign key enforcement.
