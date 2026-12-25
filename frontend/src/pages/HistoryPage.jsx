import React, { useMemo, useState } from 'react';
import { SearchIcon } from '../components/Icons.jsx';
import { formatDateTime } from '../utils/format.js';

function actionBadgeTone(action) {
  const key = String(action || '').toLowerCase();
  if (key.includes('delete') || key.includes('cancel')) return 'danger';
  if (key.includes('complete')) return 'success';
  if (key.includes('create') || key.includes('generate')) return 'info';
  return 'neutral';
}

export function HistoryPage({ items }) {
  const [search, setSearch] = useState('');
  const [entityFilter, setEntityFilter] = useState('All');

  const list = Array.isArray(items) ? items : [];
  const entityTypes = useMemo(
    () => ['All', ...new Set(list.map((a) => a.entity_type).filter(Boolean))],
    [list],
  );

  const filtered = list.filter((a) => {
    const q = search.trim().toLowerCase();
    const matchesSearch = !q || `${a.description} ${a.action} ${a.entity_type}`.toLowerCase().includes(q);
    const matchesEntity = entityFilter === 'All' || a.entity_type === entityFilter;
    return matchesSearch && matchesEntity;
  });

  return (
    <div className="stack">
      <div className="toolbar">
        <div className="search-box">
          <span className="search-box__icon"><SearchIcon size={15} /></span>
          <input
            placeholder="Search activity history..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <select
          className="filter-select"
          aria-label="Filter by entity type"
          value={entityFilter}
          onChange={(e) => setEntityFilter(e.target.value)}
        >
          {entityTypes.map((type) => (
            <option key={type} value={type}>{type === 'All' ? 'All entities' : type}</option>
          ))}
        </select>
      </div>

      <section className="card">
        <div className="card__header">
          <div>
            <h3 className="card__title">Activity timeline</h3>
            <p className="card__subtitle">{filtered.length} event{filtered.length === 1 ? '' : 's'}</p>
          </div>
        </div>

        {filtered.length ? (
          <div>
            {filtered.map((item, idx) => (
              <div className="list-item" key={item.id || idx}>
                <span className="dot-indicator dot-indicator--low" />
                <div className="list-item__body">
                  <span className="list-item__title" style={{ whiteSpace: 'normal' }}>
                    {item.description}
                  </span>
                  <div className="list-item__meta">
                    <span>{formatDateTime(item.created_at)}</span>
                    {item.entity_type && (
                      <>
                        <span>&middot;</span>
                        <span className="badge badge--neutral">{item.entity_type}</span>
                      </>
                    )}
                    {item.action && (
                      <span className={`badge badge--${actionBadgeTone(item.action)}`}>{item.action}</span>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="empty-state">Activity appears here as you use LifeOS.</div>
        )}
      </section>
    </div>
  );
}
