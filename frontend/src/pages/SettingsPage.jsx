import React, { useState } from 'react';
import { api } from '../services/api.js';
import { CheckCircleIcon, EyeIcon, EyeOffIcon, RefreshIcon } from '../components/Icons.jsx';

function PasswordInput({ value, onChange, minLength, placeholder, autoComplete, id }) {
  const [visible, setVisible] = useState(false);
  return (
    <div className="password-wrap">
      <input
        id={id}
        className="field__input"
        type={visible ? 'text' : 'password'}
        required
        minLength={minLength}
        placeholder={placeholder}
        autoComplete={autoComplete}
        value={value}
        onChange={onChange}
      />
      <button
        type="button"
        className="password-toggle"
        onClick={() => setVisible((v) => !v)}
        aria-label={visible ? 'Hide password' : 'Show password'}
      >
        {visible ? <EyeOffIcon size={15} /> : <EyeIcon size={15} />}
      </button>
    </div>
  );
}

function getPasswordStrength(password) {
  if (!password) return { label: '', pct: 0, tone: 'neutral' };
  let score = 0;
  if (password.length >= 8) score += 1;
  if (password.length >= 12) score += 1;
  if (/[A-Z]/.test(password) && /[a-z]/.test(password)) score += 1;
  if (/\d/.test(password) || /[^A-Za-z0-9]/.test(password)) score += 1;
  if (score <= 1) return { label: 'Weak', pct: 28, tone: 'danger' };
  if (score <= 2) return { label: 'Fair', pct: 56, tone: 'warning' };
  if (score === 3) return { label: 'Good', pct: 78, tone: 'info' };
  return { label: 'Strong', pct: 100, tone: 'success' };
}

export function SettingsPage({ value, user, onUserChange, onRefresh }) {
  const [email, setEmail] = useState(user?.email || '');
  const [emailPassword, setEmailPassword] = useState('');
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');
  const [savingEmail, setSavingEmail] = useState(false);
  const [savingPassword, setSavingPassword] = useState(false);

  const strength = getPasswordStrength(newPassword);

  async function saveEmail(e) {
    e.preventDefault();
    setError('');
    setNotice('');
    setSavingEmail(true);
    try {
      const updated = await api.changeEmail({ email, current_password: emailPassword });
      onUserChange(updated);
      setEmail(updated.email);
      setEmailPassword('');
      setNotice('Email updated.');
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingEmail(false);
    }
  }

  async function savePassword(e) {
    e.preventDefault();
    setError('');
    setNotice('');
    if (newPassword.length < 8) {
      setError('New password must be at least 8 characters long.');
      return;
    }
    if (newPassword === currentPassword) {
      setError('New password must be different from your current password.');
      return;
    }
    if (newPassword !== confirmPassword) {
      setError('New passwords do not match.');
      return;
    }
    setSavingPassword(true);
    try {
      await api.changePassword({ current_password: currentPassword, new_password: newPassword });
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
      setNotice('Password updated successfully.');
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingPassword(false);
    }
  }

  const aiOnline = Boolean(value?.ai?.model_available);

  return (
    <div className="stack">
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

      <section className="grid-2">
        <article className="card">
          <div className="card__header">
            <div>
              <span className="eyebrow">Account</span>
              <h3 className="card__title" style={{ marginTop: 4 }}>Profile details</h3>
              <p className="card__subtitle">Signed in as <strong>{user?.full_name}</strong></p>
            </div>
          </div>
          <form className="modal__form" onSubmit={saveEmail}>
            <label className="field">
              <span className="field__label">New email</span>
              <input
                className="field__input"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </label>
            <label className="field">
              <span className="field__label">Current password (for email change)</span>
              <PasswordInput
                value={emailPassword}
                onChange={(e) => setEmailPassword(e.target.value)}
                autoComplete="current-password"
                placeholder="Verify your password"
              />
            </label>
            <div>
              <button type="submit" className="btn btn-primary" disabled={savingEmail}>
                {savingEmail ? 'Updating...' : 'Update email'}
              </button>
            </div>
          </form>
        </article>

        <article className="card" id="change-password-card">
          <div className="card__header">
            <div>
              <span className="eyebrow">Security</span>
              <h3 className="card__title" style={{ marginTop: 4 }}>Change password</h3>
              <p className="card__subtitle">Passwords are hashed locally with bcrypt (min 8 characters)</p>
            </div>
          </div>
          <form className="modal__form" onSubmit={savePassword}>
            <label className="field">
              <span className="field__label">Current password</span>
              <PasswordInput
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                autoComplete="current-password"
                placeholder="Enter current password"
              />
            </label>
            <label className="field">
              <span className="field__label">New password</span>
              <PasswordInput
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                minLength={8}
                autoComplete="new-password"
                placeholder="At least 8 characters"
              />
              {newPassword && (
                <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginTop: 4 }}>
                  <div className="progress-track" style={{ flex: 1, height: 6 }}>
                    <div
                      style={{
                        height: '100%',
                        width: `${strength.pct}%`,
                        borderRadius: 999,
                        transition: 'width 0.2s ease',
                        background:
                          strength.tone === 'success'
                            ? 'var(--success)'
                            : strength.tone === 'info'
                              ? 'var(--primary)'
                              : strength.tone === 'warning'
                                ? 'var(--warning)'
                                : 'var(--danger)',
                      }}
                    />
                  </div>
                  <span className={`badge badge--${strength.tone}`}>{strength.label}</span>
                </div>
              )}
            </label>
            <label className="field">
              <span className="field__label">Confirm new password</span>
              <PasswordInput
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                minLength={8}
                autoComplete="new-password"
                placeholder="Re-enter new password"
              />
            </label>
            <div>
              <button type="submit" className="btn btn-primary" disabled={savingPassword}>
                {savingPassword ? 'Saving...' : 'Save new password'}
              </button>
            </div>
          </form>
        </article>

        <article className="card">
          <div className="card__header">
            <div>
              <span className="eyebrow">System</span>
              <h3 className="card__title" style={{ marginTop: 4 }}>Application</h3>
            </div>
            <span className={`badge badge--${value?.health?.status === 'ok' ? 'success' : 'danger'}`}>
              <span className="status-dot" />
              {value?.health?.status === 'ok' ? 'Healthy' : 'Unavailable'}
            </span>
          </div>
          <div className="stack" style={{ gap: 8, fontSize: 13.5, color: 'var(--text-secondary)' }}>
            <div>LifeOS &middot; Local single-user workspace</div>
            <div>Database: SQLite (foreign keys enabled)</div>
            <div>API Status: {value?.health?.status || 'Unavailable'}</div>
          </div>
        </article>

        <article className="card">
          <div className="card__header">
            <div>
              <span className="eyebrow">AI Runtime</span>
              <h3 className="card__title" style={{ marginTop: 4 }}>Local AI (Ollama)</h3>
            </div>
            <span className={`badge badge--${aiOnline ? 'success' : 'warning'}`}>
              <span className="status-dot" />
              {aiOnline ? 'Ready' : 'Offline'}
            </span>
          </div>
          <div className="stack" style={{ gap: 10, fontSize: 13.5, color: 'var(--text-secondary)' }}>
            <div>{value?.ai?.message || 'Checking connection...'}</div>
            <div>Configured model: <strong>{value?.ai?.configured_model || 'llama3.2:3b'}</strong></div>
            <div>
              <button type="button" className="btn btn-secondary btn-sm" onClick={onRefresh}>
                <RefreshIcon size={14} />
                <span>Retry connection</span>
              </button>
            </div>
          </div>
        </article>
      </section>
    </div>
  );
}
