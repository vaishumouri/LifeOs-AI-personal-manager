import React, { useState } from 'react';
import { categoryTone, formatDate, formatDuration, priorityTone } from '../utils/format.js';

export function PrioritiesPage({ items }) {
  const [categoryFilter, setCategoryFilter] = useState('All');
  const list = Array.isArray(items) ? items : [];
  const filtered = list.filter((item) => categoryFilter === 'All' || item.category === categoryFilter);

  return (
    <div className="stack">
      <div className="toolbar">
        {['All', 'Critical', 'High', 'Medium', 'Low'].map((cat) => (
          <button
            key={cat}
            type="button"
            className={`btn btn-sm ${categoryFilter === cat ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setCategoryFilter(cat)}
          >
            {cat}
          </button>
        ))}
      </div>

      <section className="card">
        <div className="card__header">
          <div>
            <h3 className="card__title">Smart priority ranking</h3>
            <p className="card__subtitle">
              Deterministic score based on importance, urgency, deadline proximity, and duration
            </p>
          </div>
          <span className="badge badge--neutral">{filtered.length} ranked</span>
        </div>

        {filtered.length ? (
          <div>
            {filtered.map((item, idx) => (
              <div className="rank-item" key={item.task_id}>
                <div className="rank-num">{String(idx + 1).padStart(2, '0')}</div>
                <div className="list-item__body">
                  <span className="list-item__title">{item.title}</span>
                  <div className="list-item__meta">
                    <span className={`badge badge--${priorityTone(item.priority)}`}>{item.priority}</span>
                    {item.is_overdue && <span className="badge badge--danger">Overdue</span>}
                    <span>{formatDate(item.deadline)}</span>
                    <span>&middot;</span>
                    <span>{formatDuration(item.estimated_duration_minutes)}</span>
                    {item.goal_title && (
                      <>
                        <span>&middot;</span>
                        <span className="badge badge--purple">{item.goal_title}</span>
                      </>
                    )}
                  </div>
                  <small style={{ color: 'var(--text-secondary)', fontSize: 12, marginTop: 2 }}>
                    {item.reason}
                  </small>
                </div>
                <div className="rank-item__score-box">
                  <span className={`badge badge--${categoryTone(item.category)}`}>
                    {Math.round(item.score)} &middot; {item.category}
                  </span>
                  <div className="progress-track" style={{ width: 92, height: 6 }}>
                    <div className="progress-fill" style={{ width: `${Math.min(100, item.score)}%` }} />
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="empty-state">Add active tasks to see smart priorities.</div>
        )}
      </section>
    </div>
  );
}
