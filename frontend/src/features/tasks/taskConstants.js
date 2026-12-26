export const TASK_VIEWS = [
  { id: 'today', label: 'Today' },
  { id: 'upcoming', label: 'Upcoming' },
  { id: 'overdue', label: 'Overdue' },
  { id: 'completed', label: 'Completed' },
  { id: 'all', label: 'All Tasks' },
];

export const TASK_PRIORITIES = [
  {
    value: 'high',
    label: 'High',
    badge: 'bg-rose-50 text-rose-700 ring-rose-200 dark:bg-rose-950/50 dark:text-rose-300 dark:ring-rose-900/70',
  },
  {
    value: 'medium',
    label: 'Medium',
    badge: 'bg-amber-50 text-amber-700 ring-amber-200 dark:bg-amber-950/50 dark:text-amber-300 dark:ring-amber-900/70',
  },
  {
    value: 'low',
    label: 'Low',
    badge: 'bg-sky-50 text-sky-700 ring-sky-200 dark:bg-sky-950/50 dark:text-sky-300 dark:ring-sky-900/70',
  },
];

export const TASK_STATUSES = [
  { value: 'pending', label: 'Pending' },
  { value: 'in_progress', label: 'In Progress' },
  { value: 'completed', label: 'Completed' },
  { value: 'postponed', label: 'Postponed' },
  { value: 'cancelled', label: 'Cancelled' },
];

export function getPriorityMeta(value) {
  return TASK_PRIORITIES.find((p) => p.value === value) || TASK_PRIORITIES[1];
}

export function getStatusLabel(value) {
  return TASK_STATUSES.find((s) => s.value === value)?.label || 'Pending';
}

export function isoToLocalDateTimeInput(isoValue) {
  if (!isoValue) return '';
  const date = new Date(isoValue);
  if (Number.isNaN(date.getTime())) return '';
  const pad = (n) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(
    date.getHours(),
  )}:${pad(date.getMinutes())}`;
}

export function localDateTimeInputToIso(inputValue) {
  if (!inputValue) return null;
  const date = new Date(inputValue);
  if (Number.isNaN(date.getTime())) return null;
  return date.toISOString();
}

export function formatDueDate(isoValue, timezone) {
  if (!isoValue) return null;
  const date = new Date(isoValue);
  if (Number.isNaN(date.getTime())) return null;
  try {
    return new Intl.DateTimeFormat('en-US', {
      month: 'short',
      day: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
      timeZone: timezone || undefined,
    }).format(date);
  } catch {
    return date.toLocaleString();
  }
}

export function isTaskOverdue(task, timezone) {
  if (!task?.due_at || task.status === 'completed' || task.status === 'cancelled') return false;
  const due = new Date(task.due_at);
  if (Number.isNaN(due.getTime())) return false;
  const fmt = (d) => {
    try {
      return new Intl.DateTimeFormat('en-CA', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        timeZone: timezone || undefined,
      }).format(d);
    } catch {
      return d.toISOString().slice(0, 10);
    }
  };
  return fmt(due) < fmt(new Date());
}
