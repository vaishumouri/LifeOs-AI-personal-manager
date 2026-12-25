export function getLocalTodayISO() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

export function formatDate(value) {
  if (!value) return 'No due date';
  const text = String(value).slice(0, 10);
  const parts = text.split('-');
  if (parts.length !== 3) return String(value);
  const dt = new Date(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]));
  if (Number.isNaN(dt.getTime())) return String(value);
  return dt.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
}

export function formatDateTime(value) {
  if (!value) return '';
  const dt = new Date(value);
  if (Number.isNaN(dt.getTime())) return String(value).replace('T', ' ').slice(0, 16);
  return dt.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function formatDuration(minutes) {
  const mins = Number(minutes) || 0;
  if (mins < 60) return `${mins}m`;
  const h = Math.floor(mins / 60);
  const m = mins % 60;
  return m ? `${h}h ${m}m` : `${h}h`;
}

export function getGreeting() {
  const hour = new Date().getHours();
  if (hour < 12) return 'Good morning';
  if (hour < 17) return 'Good afternoon';
  return 'Good evening';
}

export function priorityTone(priority) {
  const key = String(priority || '').toLowerCase();
  if (key === 'high' || key === 'critical') return 'danger';
  if (key === 'medium') return 'warning';
  return 'neutral';
}

export function statusTone(status) {
  const key = String(status || '').toLowerCase();
  if (key === 'completed') return 'success';
  if (key === 'in progress' || key === 'active') return 'info';
  if (key === 'on hold') return 'warning';
  if (key === 'cancelled' || key === 'missed') return 'danger';
  return 'neutral';
}

export function categoryTone(category) {
  const key = String(category || '').toLowerCase();
  if (key === 'critical') return 'danger';
  if (key === 'high') return 'warning';
  if (key === 'medium') return 'info';
  return 'neutral';
}

export function getInitials(name) {
  const parts = String(name || 'U').trim().split(/\s+/);
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}
