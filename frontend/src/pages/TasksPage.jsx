import React, { useEffect, useState } from 'react';
import { api } from '../services/api.js';
import {
  CloseIcon,
  EditIcon,
  PlusIcon,
  SearchIcon,
  TrashIcon,
} from '../components/Icons.jsx';
import { formatDate, formatDuration, priorityTone, statusTone } from '../utils/format.js';

const STATUS_OPTIONS = ['Pending', 'In Progress', 'Completed', 'Cancelled'];
const PRIORITY_OPTIONS = ['Low', 'Medium', 'High'];

function emptyForm() {
  return {
    title: '',
    description: '',
    priority: 'Medium',
    status: 'Pending',
    deadline: '',
    estimated_duration_minutes: 30,
    goal_id: '',
  };
}

export function TasksPage({ items, goals = [], changed }) {
  const [quickTitle, setQuickTitle] = useState('');
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('All');
  const [priorityFilter, setPriorityFilter] = useState('All');
  const [overdueOnly, setOverdueOnly] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(emptyForm);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const list = Array.isArray(items) ? items : [];
  const filtered = list.filter((t) => {
    const q = search.trim().toLowerCase();
    const matchesSearch = !q || `${t.title} ${t.description || ''} ${t.goal_title || ''}`.toLowerCase().includes(q);
    const matchesStatus = statusFilter === 'All' || t.status === statusFilter;
    const matchesPriority = priorityFilter === 'All' || t.priority === priorityFilter;
    const matchesOverdue = !overdueOnly || t.is_overdue;
    return matchesSearch && matchesStatus && matchesPriority && matchesOverdue;
  });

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
    setForm(emptyForm());
    setError('');
    setModalOpen(true);
  }

  function openEdit(task) {
    setEditing(task);
    setForm({
      title: task.title || '',
      description: task.description || '',
      priority: task.priority || 'Medium',
      status: task.status || 'Pending',
      deadline: task.deadline || '',
      estimated_duration_minutes: task.estimated_duration_minutes || 30,
      goal_id: task.goal_id ? String(task.goal_id) : '',
    });
    setError('');
    setModalOpen(true);
  }

  async function handleQuickAdd(e) {
    e.preventDefault();
    if (!quickTitle.trim()) return;
    setError('');
    try {
      await api.createTask({
        title: quickTitle.trim(),
        priority: 'Medium',
        status: 'Pending',
        estimated_duration_minutes: 30,
      });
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
        priority: form.priority,
        status: form.status,
        deadline: form.deadline || null,
        estimated_duration_minutes: Number(form.estimated_duration_minutes) || 30,
        goal_id: form.goal_id ? Number(form.goal_id) : null,
      };
      if (editing) {
        await api.updateTask(editing.id, {
          ...payload,
          clear_deadline: !form.deadline,
          clear_goal: !form.goal_id,
        });
      } else {
        await api.createTask(payload);
      }
      setModalOpen(false);
      changed();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function handleStatusChange(task, newStatus) {
    setError('');
    try {
      await api.updateTask(task.id, { status: newStatus });
      changed();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleDelete(task) {
    if (!window.confirm(`Delete "${task.title}"?`)) return;
    setError('');
    try {
      await api.deleteTask(task.id);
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
          aria-label="Task title"
          required
          placeholder="What needs to get done?"
          value={quickTitle}
          onChange={(e) => setQuickTitle(e.target.value)}
        />
        <button type="submit" className="btn btn-primary">
          <PlusIcon size={15} />
          <span>Add task</span>
        </button>
        <button type="button" className="btn btn-secondary" onClick={openCreate}>
          Detailed task
        </button>
      </form>

      <div className="toolbar">
        <div className="search-box">
          <span className="search-box__icon"><SearchIcon size={15} /></span>
          <input
            placeholder="Search tasks, notes, or goals..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <select
          className="filter-select"
          aria-label="Filter by status"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
        >
          <option value="All">All statuses</option>
          {STATUS_OPTIONS.map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>
        <select
          className="filter-select"
          aria-label="Filter by priority"
          value={priorityFilter}
          onChange={(e) => setPriorityFilter(e.target.value)}
        >
          <option value="All">All priorities</option>
          {PRIORITY_OPTIONS.map((p) => (
            <option key={p} value={p}>{p}</option>
          ))}
        </select>
        <label className="checkbox-pill">
          <input
            type="checkbox"
            checked={overdueOnly}
            onChange={(e) => setOverdueOnly(e.target.checked)}
          />
          <span>Overdue only</span>
        </label>
      </div>

      <section className="card">
        <div className="card__header">
          <div>
            <h3 className="card__title">Tasks</h3>
            <p className="card__subtitle">
              Showing {filtered.length} of {list.length} task{list.length === 1 ? '' : 's'}
            </p>
          </div>
        </div>

        {filtered.length ? (
          <div>
            {filtered.map((task) => (
              <div className="list-item" key={task.id}>
                <span className={`dot-indicator dot-indicator--${String(task.priority).toLowerCase()}`} />
                <div className="list-item__body">
                  <span
                    className={`list-item__title${task.status === 'Completed' ? ' list-item__title--done' : ''}`}
                  >
                    {task.title}
                  </span>
                  <div className="list-item__meta">
                    <span className={`badge badge--${priorityTone(task.priority)}`}>{task.priority}</span>
                    {task.is_overdue && <span className="badge badge--danger">Overdue</span>}
                    <span>{formatDate(task.deadline)}</span>
                    <span>&middot;</span>
                    <span>{formatDuration(task.estimated_duration_minutes)}</span>
                    {task.goal_title && (
                      <>
                        <span>&middot;</span>
                        <span className="badge badge--purple">{task.goal_title}</span>
                      </>
                    )}
                  </div>
                </div>

                <select
                  className="filter-select"
                  aria-label={`Status for ${task.title}`}
                  value={task.status}
                  onChange={(e) => handleStatusChange(task, e.target.value)}
                >
                  {STATUS_OPTIONS.map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>

                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  aria-label={`Edit ${task.title}`}
                  onClick={() => openEdit(task)}
                >
                  <EditIcon size={15} />
                </button>
                <button
                  type="button"
                  className="btn btn-danger-ghost btn-sm"
                  aria-label={`Delete ${task.title}`}
                  onClick={() => handleDelete(task)}
                >
                  <TrashIcon size={15} />
                </button>
              </div>
            ))}
          </div>
        ) : (
          <div className="empty-state">
            <span>No matching tasks. Try adjusting filters or add your first task above.</span>
          </div>
        )}
      </section>

      {modalOpen && (
        <div className="modal-backdrop" onClick={() => setModalOpen(false)}>
          <div className="modal" role="dialog" aria-modal="true" onClick={(e) => e.stopPropagation()}>
            <div className="modal__header">
              <h3>{editing ? 'Edit task' : 'Create task'}</h3>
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
                  placeholder="Optional details or context..."
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                />
              </label>

              <div className="modal__row">
                <label className="field">
                  <span className="field__label">Priority</span>
                  <select
                    className="field__select"
                    value={form.priority}
                    onChange={(e) => setForm({ ...form, priority: e.target.value })}
                  >
                    {PRIORITY_OPTIONS.map((p) => (
                      <option key={p} value={p}>{p}</option>
                    ))}
                  </select>
                </label>

                <label className="field">
                  <span className="field__label">Status</span>
                  <select
                    className="field__select"
                    value={form.status}
                    onChange={(e) => setForm({ ...form, status: e.target.value })}
                  >
                    {STATUS_OPTIONS.map((s) => (
                      <option key={s} value={s}>{s}</option>
                    ))}
                  </select>
                </label>
              </div>

              <div className="modal__row">
                <label className="field">
                  <span className="field__label">Deadline</span>
                  <input
                    className="field__input"
                    type="date"
                    value={form.deadline}
                    onChange={(e) => setForm({ ...form, deadline: e.target.value })}
                  />
                </label>

                <label className="field">
                  <span className="field__label">Duration (minutes)</span>
                  <input
                    className="field__input"
                    type="number"
                    min="5"
                    max="1440"
                    step="5"
                    value={form.estimated_duration_minutes}
                    onChange={(e) => setForm({ ...form, estimated_duration_minutes: e.target.value })}
                  />
                </label>
              </div>

              <label className="field">
                <span className="field__label">Linked goal</span>
                <select
                  className="field__select"
                  value={form.goal_id}
                  onChange={(e) => setForm({ ...form, goal_id: e.target.value })}
                >
                  <option value="">No linked goal</option>
                  {goals.map((g) => (
                    <option key={g.id} value={String(g.id)}>{g.title}</option>
                  ))}
                </select>
              </label>

              <div className="modal__footer">
                <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={saving}>
                  {saving ? 'Saving...' : editing ? 'Save changes' : 'Create task'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
