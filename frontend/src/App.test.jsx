import React from 'react';
import { afterEach, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import App from './App.jsx';

vi.mock('recharts', async () => {
  const actual = await vi.importActual('recharts');
  return {
    ...actual,
    ResponsiveContainer: ({ children }) => <div style={{ width: 600, height: 240 }}>{children}</div>,
  };
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  sessionStorage.clear();
  localStorage.clear();
});

const authResult = {
  access_token: 'test-token',
  user: { id: 1, full_name: 'Test User', email: 'test@example.com' },
};

const sampleTasks = [
  {
    id: 1,
    title: 'Prepare demo deck',
    description: 'Slides for review',
    priority: 'High',
    status: 'Pending',
    deadline: '2026-12-25',
    estimated_duration_minutes: 45,
    goal_id: 1,
    goal_title: 'Finish LifeOS',
    is_overdue: false,
  },
];

const sampleGoals = [
  {
    id: 1,
    title: 'Finish LifeOS',
    description: 'Complete UI upgrade',
    target_date: '2026-12-31',
    progress: 50,
    status: 'Active',
    linked_task_count: 1,
    completed_task_count: 0,
  },
];

function mockApi({ dashboardFailure = false } = {}) {
  return vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input);
    if (url.includes('/auth/status')) {
      return new Response(JSON.stringify({ has_users: true }), { status: 200 });
    }
    if (url.includes('/auth/login')) {
      return new Response(JSON.stringify(authResult), { status: 200 });
    }
    if (url.includes('/auth/register')) {
      return new Response(JSON.stringify(authResult), { status: 201 });
    }
    if (url.includes('/dashboard/summary')) {
      if (dashboardFailure) {
        return new Response(JSON.stringify({ detail: 'API unavailable' }), { status: 503 });
      }
      return new Response(
        JSON.stringify({
          metrics: {
            total_tasks: 3,
            completed_tasks: 1,
            pending_tasks: 1,
            in_progress_tasks: 1,
            overdue_tasks: 0,
            active_goals: 1,
            goal_completion_pct: 50,
            completion_rate_pct: 33.3,
            completed_today: 0,
          },
          todays_tasks: [],
          overdue_alerts: [],
          top_priorities: [],
          recent_activity: [],
          weekly_productivity: [{ week: 'Dec 14', completed: 2, created: 3 }],
        }),
        { status: 200 },
      );
    }
    if (url.includes('/tasks')) {
      return new Response(JSON.stringify({ items: sampleTasks, total: 1 }), { status: 200 });
    }
    if (url.includes('/goals')) {
      return new Response(JSON.stringify(sampleGoals), { status: 200 });
    }
    if (url.includes('/ai/status')) {
      return new Response(
        JSON.stringify({
          is_available: false,
          model_available: false,
          configured_model: 'llama3.2:3b',
          message: 'Ollama is offline. Core LifeOS features remain available.',
        }),
        { status: 200 },
      );
    }
    if (url.includes('/ai/conversations')) {
      return new Response(JSON.stringify([]), { status: 200 });
    }
    if (url.includes('/health')) {
      return new Response(JSON.stringify({ status: 'ok' }), { status: 200 });
    }
    if (url.includes('/auth/password')) {
      return new Response(JSON.stringify({ message: 'Password updated successfully.' }), { status: 200 });
    }
    return new Response(JSON.stringify([]), { status: 200 });
  });
}

async function signIn() {
  fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'test@example.com' } });
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'password123' } });
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }));
}

it('authenticates, loads dashboard data and navigates to tasks with filters', async () => {
  const fetchMock = mockApi();
  render(<App />);
  expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument();
  await signIn();
  expect(await screen.findByText(/Make today count\./)).toBeInTheDocument();
  expect(screen.getByText('3')).toBeInTheDocument();

  fireEvent.click(screen.getByRole('button', { name: 'Switch to dark mode' }));
  expect(document.documentElement.dataset.theme).toBe('dark');
  expect(localStorage.getItem('lifeos-theme')).toBe('dark');

  fireEvent.click(screen.getByRole('button', { name: /My Tasks/ }));
  await waitFor(() => expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining('/tasks'), expect.anything()));
  expect(screen.getByPlaceholderText('What needs to get done?')).toBeInTheDocument();
  expect(await screen.findByText('Prepare demo deck')).toBeInTheDocument();

  fireEvent.change(screen.getByLabelText('Filter by priority'), { target: { value: 'Low' } });
  expect(screen.getByText(/No matching tasks/)).toBeInTheDocument();

  fireEvent.change(screen.getByLabelText('Filter by priority'), { target: { value: 'All' } });
  fireEvent.click(screen.getByLabelText('Edit Prepare demo deck'));
  expect(screen.getByRole('dialog')).toBeInTheDocument();
  expect(screen.getByRole('heading', { name: 'Edit task' })).toBeInTheDocument();
});

it('navigates to goals and shows offline AI status cleanly', async () => {
  mockApi();
  render(<App />);
  await screen.findByRole('heading', { name: 'Welcome back' });
  await signIn();
  await screen.findByText(/Make today count\./);

  fireEvent.click(screen.getByRole('button', { name: /My Goals/ }));
  expect(await screen.findByText('Finish LifeOS')).toBeInTheDocument();
  expect(screen.getByText('50%')).toBeInTheDocument();

  fireEvent.click(screen.getByRole('button', { name: /AI Assistant/ }));
  expect(await screen.findByText('Ollama Offline')).toBeInTheDocument();
  expect(screen.getByText('What should I complete today?')).toBeInTheDocument();
});

it('offers a first-run account setup', async () => {
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) =>
    String(input).includes('/auth/status')
      ? new Response(JSON.stringify({ has_users: false }), { status: 200 })
      : new Response(JSON.stringify(authResult), { status: 201 }),
  );
  render(<App />);
  expect(await screen.findByRole('heading', { name: 'Create your account' })).toBeInTheDocument();
  expect(screen.getByLabelText('Full name')).toBeRequired();
});

it('shows a retryable API error after sign-in', async () => {
  mockApi({ dashboardFailure: true });
  render(<App />);
  await screen.findByRole('heading', { name: 'Welcome back' });
  await signIn();
  expect(await screen.findByRole('alert')).toHaveTextContent('API unavailable');
  expect(screen.getByRole('button', { name: 'Retry' })).toBeInTheDocument();
});

it('validates and submits password changes in Settings', async () => {
  const fetchMock = mockApi();
  render(<App />);
  await screen.findByRole('heading', { name: 'Welcome back' });
  await signIn();
  await screen.findByText(/Make today count\./);

  fireEvent.click(screen.getByRole('button', { name: /Settings/ }));
  expect(await screen.findByRole('heading', { name: 'Change password' })).toBeInTheDocument();

  const currentInputs = screen.getAllByPlaceholderText('Enter current password');
  fireEvent.change(currentInputs[0], { target: { value: 'oldpass123' } });
  fireEvent.change(screen.getByPlaceholderText('At least 8 characters'), { target: { value: 'NewStrongPass1!' } });
  fireEvent.change(screen.getByPlaceholderText('Re-enter new password'), { target: { value: 'MismatchPass1!' } });
  fireEvent.click(screen.getByRole('button', { name: 'Save new password' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('New passwords do not match.');

  fireEvent.change(screen.getByPlaceholderText('Re-enter new password'), { target: { value: 'NewStrongPass1!' } });
  fireEvent.click(screen.getByRole('button', { name: 'Save new password' }));
  expect(await screen.findByRole('status')).toHaveTextContent('Password updated successfully.');
  expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining('/auth/password'), expect.objectContaining({ method: 'PATCH' }));
});

it('collapses and expands the sidebar with persistence', async () => {
  mockApi();
  render(<App />);
  await screen.findByRole('heading', { name: 'Welcome back' });
  await signIn();
  await screen.findByText(/Make today count\./);

  const collapseBtn = screen.getByRole('button', { name: 'Collapse sidebar' });
  fireEvent.click(collapseBtn);
  expect(localStorage.getItem('lifeos-sidebar-collapsed')).toBe('true');

  const expandBtn = screen.getByRole('button', { name: 'Expand sidebar' });
  fireEvent.click(expandBtn);
  expect(localStorage.getItem('lifeos-sidebar-collapsed')).toBe('false');
});
