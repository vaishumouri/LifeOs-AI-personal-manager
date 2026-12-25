import React, { useEffect, useState } from 'react';
import { api } from '../services/api.js';
import { CloseIcon, EditIcon, PlusIcon, TrashIcon } from '../components/Icons.jsx';
import { formatDate, statusTone } from '../utils/format.js';

const GOAL_STATUSES = ['Active', 'Completed', 'On Hold', 'Cancelled'];

function emptyGoal() {
  return {
    title: '',
    description: '',
    target_date: '',
    progress: 0,
    status: 'Active',
  };
}

export function GoalsPage({ items, changed }) {
  const [quickTitle, setQuickTitle] = useState('');
  const [statusFilter, setStatusFilter] = useState('All');
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(emptyGoal);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const list = Array.isArray(items) ? items : [];
  const filtered = list.filter((g) => statusFilter === 'All' || g.status === statusFilter);

  useEffect(() => {
    if (!modalOpen) return;
    const onKey = (e) => {
      if (e.key === 'Escape') setModalOpen(false);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [modalOpen]);

  function openCreate() {
    setEditing(null);
    setForm(emptyGoal());
    setError('');
    setModalOpen(true);
  }

  function openEdit(goal) {
    setEditing(goal);
    setForm({
      title: goal.title || '',
      description: goal.description || '',
      target_date: goal.target_date || '',
      progress: goal.progress ?? 0,
      status: goal.status || 'Active',
    });
    setError('');
    setModalOpen(true);
  }

  async function handleQuickAdd(e) {
    e.preventDefault();
    if (!quickTitle.trim()) return;
    setError('');
    try {
      await api.createGoal({ title: quickTitle.trim(), progress: 0, status: 'Active' });
      setQuickTitle('');
      changed();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleSaveModal(e) {
    e.preventDefault();
    setSaving(true);
    setError('');
    try {
      const payload = {
        title: form.title.trim(),
        description: form.description.trim(),
        target_date: form.target_date || null,
        progress: Number(form.progress) || 0,
        status: form.status,
      };
      if (editing) {
        await api.updateGoal(editing.id, {
          ...payload,
          clear_target_date: !form.target_date,
        });
      } else {
        await api.createGoal(payload);
      }
      setModalOpen(false);
      changed();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function handleProgress(goal, progress) {
    setError('');
    try {
      await api.updateGoal(goal.id, { progress });
      changed();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleDelete(goal) {
    if (!window.confirm(`Delete goal "${goal.title}"?`)) return;
    setError('');
    try {
      await api.deleteGoal(goal.id);
      changed();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="stack">
      {error && (
        <div className="banner banner--error" role="alert" style={{ marginBottom: 0 }}>
          <span>{error}</span>
          <button className="btn btn-ghost btn-sm" onClick={() => setError('')}>Dismiss</button>
        </div>
      )}

      <form className="inline-add" onSubmit={handleQuickAdd}>
        <input
          aria-label="Goal title"
          required
          placeholder="Name a goal you want to achieve..."
          value={quickTitle}
          onChange={(e) => setQuickTitle(e.target.value)}
        />
        <button type="submit" className="btn btn-primary">
          <PlusIcon size={15} />
          <span>Create goal</span>
        </button>
        <button type="button" className="btn btn-secondary" onClick={openCreate}>
          Detailed goal
        </button>
      </form>

      <div className="toolbar">
        <select
          className="filter-select"
          aria-label="Filter goals by status"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
        >
          <option value="All">All statuses</option>
          {GOAL_STATUSES.map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>
      </div>

      {filtered.length ? (
        <section className="grid-2">
          {filtered.map((goal) => (
            <article className="card goal-card" key={goal.id}>
              <div className="goal-card__top">
                <div>
                  <span className={`badge badge--${statusTone(goal.status)}`}>{goal.status}</span>
                  <h3 className="goal-card__title">{goal.title}</h3>
                  <p className="goal-card__desc">{goal.description || 'Keep making steady progress.'}</p>
                </div>
                <div className="goal-card__actions">
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    aria-label={`Edit ${goal.title}`}
                    onClick={() => openEdit(goal)}
                  >
                    <EditIcon size={15} />
                  </button>
                  <button
                    type="button"
                    className="btn btn-danger-ghost btn-sm"
                    aria-label={`Delete ${goal.title}`}
                    onClick={() => handleDelete(goal)}
                  >
                    <TrashIcon size={15} />
                  </button>
                </div>
              </div>

              <div>
                <div className="progress-track">
                  <div
                    className={`progress-fill${goal.progress >= 100 ? ' progress-fill--success' : ''}`}
                    style={{ width: `${goal.progress}%` }}
                  />
                </div>
                <div className="goal-card__slider-row" style={{ marginTop: 10 }}>
                  <input
                    aria-label={`Progress for ${goal.title}`}
                    type="range"
                    min="0"
                    max="100"
                    value={goal.progress}
                    onChange={(e) => handleProgress(goal, Number(e.target.value))}
                  />
                  <span className="goal-card__pct">{goal.progress}%</span>
                </div>
              </div>

              <div className="goal-card__footer">
                <span>Target: {goal.target_date ? formatDate(goal.target_date) : 'Open-ended'}</span>
                <span>
                  {goal.completed_task_count ?? 0}/{goal.linked_task_count ?? 0} linked tasks done
                </span>
              </div>
            </article>
          ))}
        </section>
      ) : (
        <div className="card empty-state">
          <span>Your goals will appear here. Create one above to track progress.</span>
        </div>
      )}

      {modalOpen && (
        <div className="modal-backdrop" onClick={() => setModalOpen(false)}>
          <div className="modal" role="dialog" aria-modal="true" onClick={(e) => e.stopPropagation()}>
            <div className="modal__header">
              <h3>{editing ? 'Edit goal' : 'Create goal'}</h3>
              <button type="button" className="btn btn-ghost btn-sm" onClick={() => setModalOpen(false)} aria-label="Close modal">
                <CloseIcon size={16} />
              </button>
            </div>
            <form className="modal__form" onSubmit={handleSaveModal}>
              <label className="field">
                <span className="field__label">Title</span>
                <input
                  className="field__input"
                  required
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                />
              </label>

              <label className="field">
                <span className="field__label">Description</span>
                <textarea
                  className="field__textarea"
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                />
              </label>

              <div className="modal__row">
                <label className="field">
                  <span className="field__label">Status</span>
                  <select
                    className="field__select"
                    value={form.status}
                    onChange={(e) => setForm({ ...form, status: e.target.value })}
                  >
                    {GOAL_STATUSES.map((s) => (
                      <option key={s} value={s}>{s}</option>
                    ))}
                  </select>
                </label>

                <label className="field">
                  <span className="field__label">Target date</span>
                  <input
                    className="field__input"
                    type="date"
                    value={form.target_date}
                    onChange={(e) => setForm({ ...form, target_date: e.target.value })}
                  />
                </label>
              </div>

              <label className="field">
                <span className="field__label">Progress ({form.progress}%)</span>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={form.progress}
                  onChange={(e) => setForm({ ...form, progress: Number(e.target.value) })}
                />
              </label>

              <div className="modal__footer">
                <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={saving}>
                  {saving ? 'Saving...' : editing ? 'Save changes' : 'Create goal'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
