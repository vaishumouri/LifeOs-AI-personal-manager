import React, { useEffect, useState } from 'react';
import { api } from '../services/api.js';
import { CalendarIcon, CheckCircleIcon, ClockIcon } from '../components/Icons.jsx';
import { formatDate, formatDuration, getLocalTodayISO, priorityTone } from '../utils/format.js';

export function PlannerPage({ changed }) {
  const [date, setDate] = useState(getLocalTodayISO);
  const [hours, setHours] = useState(6);
  const [startTime, setStartTime] = useState('09:00');
  const [breakMinutes, setBreakMinutes] = useState(10);
  const [plan, setPlan] = useState(null);
  const [savedPlans, setSavedPlans] = useState([]);
  const [busy, setBusy] = useState(false);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  async function loadSavedPlans() {
    try {
      const rows = await api.plans(10);
      setSavedPlans(Array.isArray(rows) ? rows : []);
    } catch {
      // Non-blocking history load
    }
  }

  useEffect(() => {
    loadSavedPlans();
  }, []);

  async function generate(e) {
    e.preventDefault();
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const generated = await api.plan({
        plan_date: date,
        available_hours: Number(hours),
        start_time: startTime,
        break_minutes: Number(breakMinutes),
      });
      setPlan(generated);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function save() {
    if (!plan) return;
    setSaving(true);
    setError('');
    setNotice('');
    try {
      await api.savePlan({
        plan_date: plan.plan_date,
        start_time: plan.start_time,
        available_minutes: plan.available_minutes,
        total_planned_minutes: plan.total_planned_minutes,
        summary: plan.summary,
        ai_notes: plan.ai_notes || '',
        source: plan.source || 'deterministic',
        items: plan.items,
        unscheduled_tasks: plan.unscheduled_tasks,
      });
      setNotice(`Plan for ${formatDate(plan.plan_date)} saved.`);
      await loadSavedPlans();
      changed();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="stack">
      <form className="card planner-controls" onSubmit={generate}>
        <label className="field">
          <span className="field__label">Planning date</span>
          <input className="field__input" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
        </label>
        <label className="field">
          <span className="field__label">Available hours</span>
          <input
            className="field__input"
            type="number"
            min="0.5"
            max="16"
            step="0.5"
            value={hours}
            onChange={(e) => setHours(e.target.value)}
          />
        </label>
        <label className="field">
          <span className="field__label">Start time</span>
          <input className="field__input" type="time" value={startTime} onChange={(e) => setStartTime(e.target.value)} />
        </label>
        <label className="field">
          <span className="field__label">Break (min)</span>
          <input
            className="field__input"
            type="number"
            min="0"
            max="60"
            step="5"
            value={breakMinutes}
            onChange={(e) => setBreakMinutes(e.target.value)}
          />
        </label>
        <button type="submit" className="btn btn-primary" disabled={busy}>
          <CalendarIcon size={15} />
          <span>{busy ? 'Generating...' : 'Generate a plan'}</span>
        </button>
      </form>

      {error && (
        <div className="banner banner--error" role="alert" style={{ marginBottom: 0 }}>
          <span>{error}</span>
        </div>
      )}

      {notice && (
        <div className="banner banner--success" role="status" style={{ marginBottom: 0 }}>
          <div className="banner__content">
            <CheckCircleIcon size={16} />
            <span>{notice}</span>
          </div>
        </div>
      )}

      {plan && (
        <section className="card">
          <div className="card__header">
            <div>
              <h3 className="card__title">Suggested schedule &middot; {formatDate(plan.plan_date)}</h3>
              <p className="card__subtitle">
                {plan.summary} ({formatDuration(plan.total_planned_minutes)} scheduled,{' '}
                {formatDuration(plan.remaining_minutes)} free)
              </p>
            </div>
            <button type="button" className="btn btn-primary" onClick={save} disabled={saving}>
              {saving ? 'Saving...' : 'Confirm and save'}
            </button>
          </div>

          {plan.items.length ? (
            <div>
              {plan.items.map((item, idx) => (
                <div className="timeline-item" key={item.task_id || idx}>
                  <span className="timeline-time">
                    {item.suggested_start} &ndash; {item.suggested_end}
                  </span>
                  <div className="list-item__body">
                    <span className="list-item__title">{item.task_title}</span>
                    <small style={{ color: 'var(--text-muted)', fontSize: 12 }}>{item.reason}</small>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <span className="badge badge--neutral">{formatDuration(item.duration_minutes)}</span>
                    <span className={`badge badge--${priorityTone(item.priority)}`}>{item.priority}</span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state">No tasks could be scheduled for this window.</div>
          )}

          {plan.unscheduled_tasks?.length > 0 && (
            <div style={{ marginTop: 18, paddingTop: 14, borderTop: '1px solid var(--border)' }}>
              <h4 style={{ margin: '0 0 10px', fontSize: 13, color: 'var(--text-secondary)' }}>
                Deferred / unscheduled ({plan.unscheduled_tasks.length})
              </h4>
              {plan.unscheduled_tasks.map((task) => (
                <div className="list-item" key={task.task_id}>
                  <ClockIcon size={14} style={{ color: 'var(--text-muted)' }} />
                  <div className="list-item__body">
                    <span className="list-item__title">{task.task_title}</span>
                    <div className="list-item__meta">
                      <span>{formatDuration(task.duration_minutes)}</span>
                      <span>&middot;</span>
                      <span>{task.reason}</span>
                    </div>
                  </div>
                  <span className={`badge badge--${priorityTone(task.priority)}`}>{task.priority}</span>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {savedPlans.length > 0 && (
        <section className="card">
          <div className="card__header">
            <div>
              <h3 className="card__title">Saved plans</h3>
              <p className="card__subtitle">Previously confirmed schedules persisted in SQLite</p>
            </div>
          </div>
          <div>
            {savedPlans.map((p) => (
              <div className="list-item" key={p.id}>
                <CalendarIcon size={15} style={{ color: 'var(--primary)' }} />
                <div className="list-item__body">
                  <span className="list-item__title">{formatDate(p.plan_date)}</span>
                  <div className="list-item__meta">
                    <span>{p.summary || 'Saved daily schedule'}</span>
                  </div>
                </div>
                <span className="badge badge--info">{formatDuration(p.total_planned_minutes)}</span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
