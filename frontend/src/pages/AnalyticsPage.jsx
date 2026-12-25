import React from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

const STATUS_COLORS = {
  Completed: '#0d9468',
  'In Progress': '#c97f10',
  Pending: '#3b63e0',
  Cancelled: '#94a3b8',
};

const TOOLTIP_STYLE = {
  background: 'var(--surface)',
  border: '1px solid var(--border)',
  borderRadius: '10px',
  fontSize: '12px',
  color: 'var(--text)',
};

export function AnalyticsPage({ value }) {
  if (!value) {
    return <div className="card empty-state">No analytics data available yet.</div>;
  }

  const dailyRows = (value.daily_completion_trend || []).map((r) => ({
    name: r.label || r.date || '',
    completed: r.completed ?? 0,
    created: r.created ?? 0,
  }));

  const weeklyRows = (value.weekly_completion_trend || []).map((r) => ({
    name: r.week || r.week_start || '',
    completed: r.completed ?? 0,
    created: r.created ?? 0,
  }));

  const monthlyRows = (value.monthly_completion_trend || []).map((r) => ({
    name: r.month || r.year_month || '',
    completed: r.completed ?? 0,
    created: r.created ?? 0,
  }));

  const statusData = Object.entries(value.status_distribution || {})
    .map(([name, val]) => ({ name, value: val }))
    .filter((item) => item.value > 0);

  return (
    <div className="stack">
      <section className="kpi-grid kpi-grid--4" style={{ marginBottom: 0 }}>
        {[
          ['Completion rate', `${value.completion_rate_pct ?? 0}%`, 'var(--primary)'],
          ['Completed', value.completed_tasks ?? 0, 'var(--success)'],
          ['Pending', value.pending_tasks ?? 0, 'var(--warning)'],
          ['Overdue', value.overdue_tasks ?? 0, 'var(--danger)'],
        ].map(([label, val, color]) => (
          <article className="kpi-card" key={label}>
            <span className="kpi-card__label">{label}</span>
            <strong className="kpi-card__value" style={{ color }}>{val}</strong>
          </article>
        ))}
      </section>

      <section className="grid-2">
        <article className="card">
          <div className="card__header">
            <div>
              <h3 className="card__title">Daily completions</h3>
              <p className="card__subtitle">Completed vs created tasks (last 14 days)</p>
            </div>
          </div>
          {dailyRows.length ? (
            <div className="chart-box">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={dailyRows} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
                  <XAxis dataKey="name" tick={{ fontSize: 10, fill: 'var(--text-muted)' }} tickLine={false} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: 'var(--text-muted)' }} axisLine={false} tickLine={false} />
                  <Tooltip contentStyle={TOOLTIP_STYLE} />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Bar dataKey="created" name="Created" fill="var(--border-strong)" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="completed" name="Completed" fill="var(--primary)" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="empty-state">No daily data yet.</div>
          )}
        </article>

        <article className="card">
          <div className="card__header">
            <div>
              <h3 className="card__title">Weekly completions</h3>
              <p className="card__subtitle">Momentum across recent weeks</p>
            </div>
          </div>
          {weeklyRows.length ? (
            <div className="chart-box">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={weeklyRows} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
                  <XAxis dataKey="name" tick={{ fontSize: 11, fill: 'var(--text-muted)' }} tickLine={false} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: 'var(--text-muted)' }} axisLine={false} tickLine={false} />
                  <Tooltip contentStyle={TOOLTIP_STYLE} />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Bar dataKey="created" name="Created" fill="var(--border-strong)" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="completed" name="Completed" fill="var(--success)" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="empty-state">No weekly data yet.</div>
          )}
        </article>

        <article className="card">
          <div className="card__header">
            <div>
              <h3 className="card__title">Task status distribution</h3>
              <p className="card__subtitle">Breakdown of all saved tasks</p>
            </div>
          </div>
          {statusData.length ? (
            <div className="chart-box chart-box--sm">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={statusData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={52}
                    outerRadius={80}
                    paddingAngle={3}
                  >
                    {statusData.map((entry) => (
                      <Cell key={entry.name} fill={STATUS_COLORS[entry.name] || '#64748b'} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={TOOLTIP_STYLE} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="empty-state">No tasks yet.</div>
          )}
        </article>

        <article className="card">
          <div className="card__header">
            <div>
              <h3 className="card__title">Goal progress</h3>
              <p className="card__subtitle">Completion across active and completed goals</p>
            </div>
          </div>
          {value.goal_progress_list?.length ? (
            <div className="stack" style={{ gap: 14 }}>
              {value.goal_progress_list.map((goal) => (
                <div key={goal.id || goal.title} style={{ display: 'grid', gap: 6 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13 }}>
                    <span style={{ fontWeight: 600 }}>{goal.title}</span>
                    <span style={{ color: 'var(--text-muted)', fontWeight: 600 }}>{goal.progress}%</span>
                  </div>
                  <div className="progress-track">
                    <div
                      className={`progress-fill${goal.progress >= 100 ? ' progress-fill--success' : ''}`}
                      style={{ width: `${goal.progress}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state">No goals yet.</div>
          )}
        </article>
      </section>

      {monthlyRows.length > 0 && (
        <article className="card">
          <div className="card__header">
            <div>
              <h3 className="card__title">Monthly overview</h3>
              <p className="card__subtitle">Long-term task throughput</p>
            </div>
          </div>
          <div className="chart-box chart-box--sm">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={monthlyRows} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
                <XAxis dataKey="name" tick={{ fontSize: 11, fill: 'var(--text-muted)' }} tickLine={false} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: 'var(--text-muted)' }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="created" name="Created" fill="var(--border-strong)" radius={[4, 4, 0, 0]} maxBarSize={36} />
                <Bar dataKey="completed" name="Completed" fill="var(--purple)" radius={[4, 4, 0, 0]} maxBarSize={36} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>
      )}
    </div>
  );
}
