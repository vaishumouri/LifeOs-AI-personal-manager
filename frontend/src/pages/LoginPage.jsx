import React, { useState } from 'react';
import { api } from '../services/api.js';
import {
  BrandLockup,
  CalendarIcon,
  CheckSquareIcon,
  EyeIcon,
  EyeOffIcon,
  MoonIcon,
  SparklesIcon,
  SunIcon,
  TrendingUpIcon,
} from '../components/Icons.jsx';

export function LoginPage({ firstRun, theme, onToggleTheme, onAuthenticated }) {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      const result = firstRun
        ? await api.register({ full_name: name, email, password })
        : await api.login({ email, password });
      sessionStorage.setItem('lifeos-token', result.access_token);
      onAuthenticated(result.user);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="login-page">
      <div className="login-card-shell">
        <section className="login-hero">
          <div className="login-hero__brand-card">
            <BrandLockup variant="dark" />
          </div>

          <div className="login-hero__body">
            <span className="login-hero__kicker">Local-First Workspace</span>
            <h1>LifeOS</h1>
            <p className="login-hero__subtitle">
              AI-Powered Personal Life Manager. Organize tasks, align goals, and plan your day with clarity.
            </p>

            <ul className="login-features">
              <li>
                <span className="login-feature-icon"><CheckSquareIcon size={16} /></span>
                <span>Smart task &amp; goal tracking persisted in SQLite</span>
              </li>
              <li>
                <span className="login-feature-icon"><TrendingUpIcon size={16} /></span>
                <span>Deterministic prioritization by urgency &amp; deadlines</span>
              </li>
              <li>
                <span className="login-feature-icon"><CalendarIcon size={16} /></span>
                <span>Time-blocked daily planner you confirm before saving</span>
              </li>
              <li>
                <span className="login-feature-icon"><SparklesIcon size={16} /></span>
                <span>Grounded local AI assistant powered by Ollama</span>
              </li>
            </ul>
          </div>

          <small className="login-hero__disclaimer">
            Independent project &middot; Not affiliated with or endorsed by MOURI Tech.
          </small>
        </section>

        <section className="login-form-panel">
          <div className="login-form-panel__top">
            <span className="eyebrow">Your Personal Workspace</span>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={onToggleTheme}
              aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`}
            >
              {theme === 'light' ? <MoonIcon size={14} /> : <SunIcon size={14} />}
              <span>{theme === 'light' ? 'Dark' : 'Light'}</span>
            </button>
          </div>

          <h2>{firstRun ? 'Create your account' : 'Welcome back'}</h2>
          <p className="login-form-panel__sub">
            {firstRun
              ? 'Set up the local owner account to get started.'
              : 'Sign in to continue to your workspace.'}
          </p>

          <form className="login-form" onSubmit={handleSubmit}>
            {firstRun && (
              <label className="field">
                <span className="field__label">Full name</span>
                <input
                  className="field__input"
                  autoComplete="name"
                  required
                  minLength="2"
                  placeholder="Alex Morgan"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
              </label>
            )}

            <label className="field">
              <span className="field__label">Email</span>
              <input
                className="field__input"
                type="email"
                autoComplete="username"
                required
                placeholder="you@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </label>

            <label className="field">
              <span className="field__label">Password</span>
              <div className="password-wrap">
                <input
                  className="field__input"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete={firstRun ? 'new-password' : 'current-password'}
                  required
                  minLength={firstRun ? 8 : 1}
                  placeholder={firstRun ? 'At least 8 characters' : 'Enter your password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
                <button
                  type="button"
                  className="password-toggle"
                  onClick={() => setShowPassword((v) => !v)}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? <EyeOffIcon size={16} /> : <EyeIcon size={16} />}
                </button>
              </div>
            </label>

            {error && (
              <div className="banner banner--error" role="alert" style={{ marginBottom: 0 }}>
                <span>{error}</span>
              </div>
            )}

            <button className="btn btn-primary btn-block" disabled={busy}>
              {busy
                ? firstRun
                  ? 'Creating account...'
                  : 'Signing in...'
                : firstRun
                  ? 'Create account'
                  : 'Sign in'}
            </button>
          </form>

          {firstRun && (
            <small className="setup-note">
              Your password is hashed locally with bcrypt. Account setup locks automatically after the first account is created.
            </small>
          )}
        </section>
      </div>
    </main>
  );
}
