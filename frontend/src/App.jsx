import React, { useCallback, useEffect, useState } from 'react';
import { api } from './services/api.js';
import {
  BarChartIcon,
  BrandLockup,
  CalendarIcon,
  CheckSquareIcon,
  HistoryIcon,
  LayoutDashboardIcon,
  LogOutIcon,
  MoonIcon,
  PanelLeftCloseIcon,
  PanelLeftOpenIcon,
  SettingsIcon,
  SparklesIcon,
  SunIcon,
  TargetIcon,
  TrendingUpIcon,
} from './components/Icons.jsx';
import { getInitials } from './utils/format.js';
import { LoginPage } from './pages/LoginPage.jsx';
import { OverviewPage } from './pages/OverviewPage.jsx';
import { TasksPage } from './pages/TasksPage.jsx';
import { GoalsPage } from './pages/GoalsPage.jsx';
import { PrioritiesPage } from './pages/PrioritiesPage.jsx';
import { PlannerPage } from './pages/PlannerPage.jsx';
import { AssistantPage } from './pages/AssistantPage.jsx';
import { AnalyticsPage } from './pages/AnalyticsPage.jsx';
import { HistoryPage } from './pages/HistoryPage.jsx';
import { SettingsPage } from './pages/SettingsPage.jsx';

const NAV_ITEMS = [
  { name: 'Overview', icon: LayoutDashboardIcon },
  { name: 'My Tasks', icon: CheckSquareIcon },
  { name: 'My Goals', icon: TargetIcon },
  { name: 'Smart Prioritization', icon: TrendingUpIcon },
  { name: 'Daily Planner', icon: CalendarIcon },
  { name: 'AI Assistant', icon: SparklesIcon },
  { name: 'Productivity Analytics', icon: BarChartIcon },
  { name: 'Activity History', icon: HistoryIcon },
  { name: 'Settings', icon: SettingsIcon },
];

function App() {
  const [page, setPage] = useState('Overview');
  const [data, setData] = useState(null);
  const [goalsCache, setGoalsCache] = useState([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [refresh, setRefresh] = useState(0);
  const [user, setUser] = useState(null);
  const [authReady, setAuthReady] = useState(false);
  const [firstRun, setFirstRun] = useState(false);
  const [theme, setTheme] = useState(() => localStorage.getItem('lifeos-theme') || 'light');
  const [sidebarCollapsed, setSidebarCollapsed] = useState(
    () => localStorage.getItem('lifeos-sidebar-collapsed') === 'true',
  );

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem('lifeos-theme', theme);
  }, [theme]);

  useEffect(() => {
    localStorage.setItem('lifeos-sidebar-collapsed', String(sidebarCollapsed));
  }, [sidebarCollapsed]);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const status = await api.authStatus();
        if (!active) return;
        setFirstRun(!status.has_users);
        const token = sessionStorage.getItem('lifeos-token');
        if (token) {
          try {
            setUser(await api.me());
          } catch {
            sessionStorage.removeItem('lifeos-token');
          }
        }
      } catch (e) {
        if (active) setError(e.message);
      } finally {
        if (active) setAuthReady(true);
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  const load = useCallback(async () => {
    if (!authReady || !user) return;
    setBusy(true);
    setError('');
    try {
      let value = null;
      if (page === 'Overview') {
        value = await api.dashboard();
      } else if (page === 'My Tasks') {
        const [tasksRes, goalsRes] = await Promise.all([api.tasks(), api.goals().catch(() => [])]);
        value = tasksRes.items;
        setGoalsCache(Array.isArray(goalsRes) ? goalsRes : []);
      } else if (page === 'My Goals') {
        value = await api.goals();
        setGoalsCache(Array.isArray(value) ? value : []);
      } else if (page === 'Smart Prioritization') {
        value = await api.priorities();
      } else if (page === 'Productivity Analytics') {
        value = await api.analytics();
      } else if (page === 'Activity History') {
        value = await api.activity();
      } else if (page === 'Settings') {
        const [health, ai] = await Promise.all([api.health(), api.aiStatus()]);
        value = { health, ai };
      }
      setData(value);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }, [authReady, page, user]);

  useEffect(() => {
    load();
  }, [load, refresh]);

  const toggleTheme = () => setTheme((t) => (t === 'light' ? 'dark' : 'light'));

  const handleQuickComplete = async (taskId) => {
    try {
      await api.updateTaskStatus(taskId, 'Completed', 'Completed from overview');
      setRefresh((x) => x + 1);
    } catch (e) {
      setError(e.message);
    }
  };

  const handleSignOut = async () => {
    try {
      await api.logout();
    } finally {
      sessionStorage.removeItem('lifeos-token');
      setUser(null);
      setData(null);
      setPage('Overview');
    }
  };

  if (!authReady) {
    return (
      <div className="auth-loading">
        <div className="spinner" />
        <span>Loading LifeOS...</span>
      </div>
    );
  }

  if (!user) {
    return (
      <LoginPage
        firstRun={firstRun}
        theme={theme}
        onToggleTheme={toggleTheme}
        onAuthenticated={(u) => {
          setUser(u);
          setError('');
        }}
      />
    );
  }

  return (
    <div className={`shell${sidebarCollapsed ? ' shell--collapsed' : ''}`} data-theme={theme}>
      <aside className={`sidebar${sidebarCollapsed ? ' sidebar--collapsed' : ''}`}>
        <div className="sidebar__brand">
          <div className="sidebar__brand-row">
            <BrandLockup variant="dark" compact={sidebarCollapsed} />
            <button
              type="button"
              className="sidebar__collapse-btn"
              onClick={() => setSidebarCollapsed((c) => !c)}
              aria-label={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              aria-expanded={!sidebarCollapsed}
              title={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            >
              {sidebarCollapsed ? <PanelLeftOpenIcon size={16} /> : <PanelLeftCloseIcon size={16} />}
            </button>
          </div>
          {!sidebarCollapsed && (
            <div className="sidebar__app-meta">
              <span className="sidebar__app-name">LifeOS</span>
              <span className="sidebar__app-tag">Personal</span>
            </div>
          )}
        </div>

        <nav className="sidebar__nav" aria-label="Main navigation">
          {NAV_ITEMS.map(({ name, icon: Icon }) => (
            <button
              key={name}
              type="button"
              className={`nav-item${page === name ? ' active' : ''}`}
              onClick={() => setPage(name)}
              title={sidebarCollapsed ? name : undefined}
              aria-label={sidebarCollapsed ? name : undefined}
            >
              <span className="nav-item__icon">
                <Icon size={17} />
              </span>
              {!sidebarCollapsed && <span className="nav-item__label">{name}</span>}
            </button>
          ))}
        </nav>

        <div className="sidebar__footer">
          <button
            type="button"
            className="user-chip"
            onClick={() => setPage('Settings')}
            title={sidebarCollapsed ? `${user.full_name} — Account & password settings` : 'Account & password settings'}
          >
            <span className="user-chip__avatar">{getInitials(user.full_name)}</span>
            {!sidebarCollapsed && (
              <div className="user-chip__info">
                <span className="user-chip__name">{user.full_name}</span>
                <span className="user-chip__email">{user.email}</span>
              </div>
            )}
          </button>
          {!sidebarCollapsed && (
            <div className="sidebar__disclaimer">
              Independent personal project<br />Not affiliated with MOURI Tech
            </div>
          )}
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <span className="eyebrow">Your Personal Workspace</span>
            <h1>{page}</h1>
          </div>
          <div className="header-actions">
            <button
              type="button"
              className="btn btn-secondary"
              onClick={toggleTheme}
              aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`}
            >
              {theme === 'light' ? <MoonIcon size={15} /> : <SunIcon size={15} />}
              <span>{theme === 'light' ? 'Dark' : 'Light'} mode</span>
            </button>
            <button type="button" className="btn btn-ghost" onClick={handleSignOut}>
              <LogOutIcon size={15} />
              <span>Sign out</span>
            </button>
          </div>
        </header>

        {error && (
          <div className="banner banner--error" role="alert">
            <span>{error}</span>
            <button type="button" className="btn btn-secondary btn-sm" onClick={load}>
              Retry
            </button>
          </div>
        )}

        {busy && (
          <div className="loading-state">
            <div className="spinner" />
            <span>Loading your workspace...</span>
          </div>
        )}

        {!busy && page === 'Overview' && (
          <OverviewPage
            value={data}
            user={user}
            onNavigate={setPage}
            onQuickComplete={handleQuickComplete}
          />
        )}
        {!busy && page === 'My Tasks' && (
          <TasksPage items={data || []} goals={goalsCache} changed={() => setRefresh((x) => x + 1)} />
        )}
        {!busy && page === 'My Goals' && (
          <GoalsPage items={data || []} changed={() => setRefresh((x) => x + 1)} />
        )}
        {!busy && page === 'Smart Prioritization' && <PrioritiesPage items={data || []} />}
        {!busy && page === 'Daily Planner' && <PlannerPage changed={() => setRefresh((x) => x + 1)} />}
        {!busy && page === 'AI Assistant' && <AssistantPage />}
        {!busy && page === 'Productivity Analytics' && <AnalyticsPage value={data} />}
        {!busy && page === 'Activity History' && <HistoryPage items={data || []} />}
        {!busy && page === 'Settings' && (
          <SettingsPage value={data} user={user} onUserChange={setUser} onRefresh={load} />
        )}
      </main>
    </div>
  );
}

export default App;
