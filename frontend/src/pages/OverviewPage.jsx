import React from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  AlertIcon,
  CalendarIcon,
  CheckCircleIcon,
  CheckSquareIcon,
  ClockIcon,
  PlusIcon,
  TargetIcon,
} from '../components/Icons.jsx';
import {
  categoryTone,
  formatDate,
  formatDateTime,
  getGreeting,
  priorityTone,
  statusTone,
} from '../utils/format.js';

export function OverviewPage({ value, user, onNavigate, onQuickComplete }) {
  if (!value) {
    return (
      <div className="card empty-state">
        <span>No dashboard data available yet.</span>
      </div>
    );
  }

  const m = value.metrics || {};
  const firstName = user?.full_name ? user.full_name.split(' ')[0] : '';
  const weeklyRows = (value.weekly_productivity || []).map((row) => ({
    name: row.week || row.label || row.date || '',
    completed: row.completed ?? 0,
    created: row.created ?? 0,
  }));

  const kpis = [
    {
      label: 'All tasks',
      value: m.total_tasks ?? 0,
      hint: `${m.pending_tasks ?? 0} pending`,
      icon: <CheckSquareIcon size={16} />,
      tone: 'tone-primary',
      color: 'var(--primary)',
    },
    {
      label: 'Completed',
      value: m.completed_tasks ?? 0,
      hint: `${m.completion_rate_pct ?? 0}% overall rate`,
      icon: <CheckCircleIcon size={16} />,
      tone: 'tone-success',
      color: 'var(--success)',
    },
    {
      label: 'In progress',
      value: m.in_progress_tasks ?? 0,
      hint: `${m.completed_today ?? 0} done today`,
      icon: <ClockIcon size={16} />,
      tone: 'tone-warning',
      color: 'var(--warning)',
    },
    {
      label: 'Overdue',
      value: m.overdue_tasks ?? 0,
      hint: m.overdue_tasks ? 'Needs attention' : 'All caught up',
      icon: <AlertIcon size={16} />,
      tone: 'tone-danger',
      color: 'var(--danger)',
    },
    {
      label: 'Active goals',
      value: m.active_goals ?? 0,
      hint: `${m.goal_completion_pct ?? 0}% avg progress`,
      icon: <TargetIcon size={16} />,
      tone: 'tone-purple',
      color: 'var(--purple)',
    },
  ];

  return (
    <div className="stack">
      <section className="hero-banner">
        <div>
          <span className="eyebrow">Personal Productivity</span>
          <h2>{firstName ? `${getGreeting()}, ${firstName}.` : 'Make today count.'}</h2>
          <p>Make today count. Here is a clear view of your tasks, goals, and weekly momentum.</p>
        </div>
        <div className="hero-banner__actions">
          <button className="btn btn-secondary" onClick={() => onNavigate('Daily Planner')}>
            <CalendarIcon size={15} />
            <span>Plan my day</span>
          </button>
          <button className="btn btn-primary" onClick={() => onNavigate('My Tasks')}>
            <PlusIcon size={15} />
            <span>Add a task</span>
          </button>
        </div>
      </section>

      {value.overdue_alerts?.length > 0 && (
        <div className="banner banner--warning" style={{ marginBottom: 0 }}>
          <div className="banner__content">
            <AlertIcon size={16} />
            <span>
              <strong>{value.overdue_alerts.length}</strong> overdue task
              {value.overdue_alerts.length === 1 ? '' : 's'} need attention (earliest:{' '}
              {value.overdue_alerts[0].title}).
            </span>
          </div>
          <button className="btn btn-secondary btn-sm" onClick={() => onNavigate('My Tasks')}>
            Review tasks
          </button>
        </div>
      )}

      <section className="kpi-grid" style={{ marginBottom: 0 }}>
        {kpis.map((item) => (
          <article className="kpi-card" key={item.label}>
            <div className="kpi-card__top">
              <span className="kpi-card__label">{item.label}</span>
              <span className={`kpi-card__icon ${item.tone}`}>{item.icon}</span>
            </div>
            <strong className="kpi-card__value" style={{ color: item.color }}>
              {item.value}
            </strong>
            <span className="kpi-card__hint">{item.hint}</span>
          </article>
        ))}
      </section>

      <section className="grid-2">
        <article className="card">
          <div className="card__header">
            <div>
              <h3 className="card__title">Today&apos;s focus</h3>
              <p className="card__subtitle">Tasks due today or currently in progress</p>
            </div>
            <button className="btn btn-ghost btn-sm" onClick={() => onNavigate('My Tasks')}>
              View all
            </button>
          </div>
          {value.todays_tasks?.length ? (
            <div>
              {value.todays_tasks.map((task) => (
                <div className="list-item" key={task.id}>
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    style={{ padding: 4 }}
                    title="Mark completed"
                    aria-label={`Mark ${task.title} as completed`}
                    onClick={() => onQuickComplete(task.id)}
                  >
                    <span className={`dot-indicator dot-indicator--${String(task.priority).toLowerCase()}`} />
                  </button>
                  <div className="list-item__body">
                    <span className="list-item__title">{task.title}</span>
                    <div className="list-item__meta">
                      <span>{formatDate(task.deadline)}</span>
                      <span>&middot;</span>
                      <span className={`badge badge--${priorityTone(task.priority)}`}>{task.priority}</span>
                    </div>
                  </div>
                  <span className={`badge badge--${statusTone(task.status)}`}>{task.status}</span>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state">
              <span>No tasks due today. You have room to plan ahead.</span>
            </div>
          )}
        </article>

        <article className="card">
          <div className="card__header">
            <div>
              <h3 className="card__title">Weekly momentum</h3>
              <p className="card__subtitle">Tasks completed vs created over the last 6 weeks</p>
            </div>
          </div>
          {weeklyRows.length ? (
            <div className="chart-box">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={weeklyRows} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
                  <XAxis
                    dataKey="name"
                    tick={{ fontSize: 11, fill: 'var(--text-muted)' }}
                    axisLine={{ stroke: 'var(--border)' }}
                    tickLine={false}
                  />
                  <YAxis
                    allowDecimals={false}
                    tick={{ fontSize: 11, fill: 'var(--text-muted)' }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <Tooltip
                    contentStyle={{
                      background: 'var(--surface)',
                      border: '1px solid var(--border)',
                      borderRadius: '10px',
                      fontSize: '12px',
                      color: 'var(--text)',
                    }}
                  />
                  <Bar dataKey="created" name="Created" fill="var(--border-strong)" radius={[4, 4, 0, 0]} maxBarSize={24} />
                  <Bar dataKey="completed" name="Completed" fill="var(--primary)" radius={[4, 4, 0, 0]} maxBarSize={24} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="empty-state">Weekly activity will appear as you complete tasks.</div>
          )}
        </article>

        <article className="card">
          <div className="card__header">
            <div>
              <h3 className="card__title">Top priorities</h3>
              <p className="card__subtitle">Ranked by urgency, importance, and deadline</p>
            </div>
            <button className="btn btn-ghost btn-sm" onClick={() => onNavigate('Smart Prioritization')}>
              Full list
            </button>
          </div>
          {value.top_priorities?.length ? (
            <div>
              {value.top_priorities.slice(0, 5).map((item) => (
                <div className="list-item" key={item.task_id}>
                  <div className="list-item__body">
                    <span className="list-item__title">{item.title}</span>
                    <div className="list-item__meta">
                      <span>{item.deadline ? `Due ${formatDate(item.deadline)}` : 'No due date'}</span>
                      <span>&middot;</span>
                      <span>{item.estimated_duration_minutes} min</span>
                    </div>
                  </div>
                  <span className={`badge badge--${categoryTone(item.category)}`}>
                    {Math.round(item.score)} &middot; {item.category}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state">Add a task to get a ranked focus list.</div>
          )}
        </article>

        <article className="card">
          <div className="card__header">
            <div>
              <h3 className="card__title">Recent activity</h3>
              <p className="card__subtitle">Latest updates across tasks, goals, and plans</p>
            </div>
            <button className="btn btn-ghost btn-sm" onClick={() => onNavigate('Activity History')}>
              History
            </button>
          </div>
          {value.recent_activity?.length ? (
            <div>
              {value.recent_activity.slice(0, 5).map((act, i) => (
                <div className="list-item" key={act.id || i}>
                  <span className="dot-indicator dot-indicator--low" />
                  <div className="list-item__body">
                    <span className="list-item__title" style={{ whiteSpace: 'normal' }}>
                      {act.description}
                    </span>
                    <div className="list-item__meta">
                      <span>{formatDateTime(act.created_at)}</span>
                      {act.entity_type && (
                        <>
                          <span>&middot;</span>
                          <span>{act.entity_type}</span>
                        </>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state">Activity will appear here as you use LifeOS.</div>
          )}
        </article>
      </section>
    </div>
  );
}
