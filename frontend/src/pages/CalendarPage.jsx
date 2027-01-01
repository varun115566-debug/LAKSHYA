import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  AlertCircle,
  Bell,
  Calendar as CalendarIcon,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Plus,
  Trash2,
} from 'lucide-react';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { useAuth } from '../context/AuthContext';
import { QuickDateModal } from '../features/calendar/QuickDateModal';
import { api } from '../services/apiClient';

const EVENT_COLORS = {
  task: 'bg-brand-50 text-brand-700 border-brand-200 dark:bg-brand-950/60 dark:text-brand-300 dark:border-brand-900',
  occurrence: 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-900',
  reminder: 'bg-amber-50 text-amber-800 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-900',
};

const REMINDER_TYPES = [
  { value: 'upcoming_task', label: 'Upcoming task' },
  { value: 'due', label: 'Due reminder' },
  { value: 'overdue', label: 'Overdue check-in' },
  { value: 'recurring_action', label: 'Recurring habit' },
  { value: 'daily_plan', label: 'Daily plan review' },
  { value: 'weekly_review', label: 'Weekly review' },
];

function toIsoDate(d) {
  const pad = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

export function CalendarPage() {
  const { accessToken } = useAuth();
  const [viewMode, setViewMode] = useState(() =>
    typeof window !== 'undefined' && window.innerWidth < 640 ? 'day' : 'month',
  ); // day | week | month
  const [anchorDate, setAnchorDate] = useState(() => new Date());

  const [events, setEvents] = useState([]);
  const [reminders, setReminders] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [tasks, setTasks] = useState([]);
  const [categories, setCategories] = useState([]);
  const [goals, setGoals] = useState([]);
  const [selectedDateIso, setSelectedDateIso] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [toast, setToast] = useState('');

  // New reminder form
  const [remType, setRemType] = useState('upcoming_task');
  const [remTaskId, setRemTaskId] = useState('');
  const [remAt, setRemAt] = useState('');
  const [remMessage, setRemMessage] = useState('');
  const [creatingRem, setCreatingRem] = useState(false);

  const showToast = (msg) => {
    setToast(msg);
    setTimeout(() => setToast(''), 3500);
  };

  const range = useMemo(() => {
    const start = new Date(anchorDate);
    const end = new Date(anchorDate);
    if (viewMode === 'day') {
      return { start, end };
    }
    if (viewMode === 'week') {
      const day = start.getDay();
      start.setDate(start.getDate() - day);
      end.setTime(start.getTime());
      end.setDate(start.getDate() + 6);
      return { start, end };
    }
    // Month grid padded to full weeks
    start.setDate(1);
    start.setDate(start.getDate() - start.getDay());
    end.setFullYear(anchorDate.getFullYear(), anchorDate.getMonth() + 1, 0);
    end.setDate(end.getDate() + (6 - end.getDay()));
    return { start, end };
  }, [anchorDate, viewMode]);

  const loadData = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError('');
    try {
      await api.dispatchDueReminders(accessToken).catch(() => null);
      const [evRes, remRes, notifRes, taskRes, catRes, goalRes] = await Promise.all([
        api.getCalendarEvents(accessToken, toIsoDate(range.start), toIsoDate(range.end)),
        api.listReminders(accessToken),
        api.listNotifications(accessToken),
        api.listTasks(accessToken, { view: 'all' }),
        api.listCategories(accessToken),
        api.listGoals(accessToken),
      ]);
      setEvents(evRes.events || []);
      setReminders(remRes || []);
      setNotifications(notifRes || []);
      setTasks(taskRes.tasks || []);
      setCategories(catRes || []);
      setGoals(goalRes.goals || []);
    } catch (err) {
      setError(err.message || 'Failed to load calendar.');
    } finally {
      setLoading(false);
    }
  }, [accessToken, range]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const shiftAnchor = (dir) => {
    const next = new Date(anchorDate);
    if (viewMode === 'day') next.setDate(next.getDate() + dir);
    else if (viewMode === 'week') next.setDate(next.getDate() + dir * 7);
    else next.setMonth(next.getMonth() + dir);
    setAnchorDate(next);
  };

  const daysList = useMemo(() => {
    const list = [];
    const cur = new Date(range.start);
    while (cur <= range.end) {
      list.push(new Date(cur));
      cur.setDate(cur.getDate() + 1);
    }
    return list;
  }, [range]);

  const eventsByDate = useMemo(() => {
    const map = {};
    events.forEach((ev) => {
      if (!map[ev.date]) map[ev.date] = [];
      map[ev.date].push(ev);
    });
    return map;
  }, [events]);

  const handleCreateReminder = async (e) => {
    e.preventDefault();
    if (!remAt) return;
    setCreatingRem(true);
    setError('');
    try {
      await api.createReminder(accessToken, {
        reminder_type: remType,
        task_id: remTaskId || null,
        remind_at: new Date(remAt).toISOString(),
        message: remMessage.trim(),
        channel: 'in_app',
      });
      setRemMessage('');
      setRemAt('');
      setRemTaskId('');
      await loadData();
      showToast('Reminder scheduled.');
    } catch (err) {
      setError(err.message || 'Failed to schedule reminder.');
    } finally {
      setCreatingRem(false);
    }
  };

  const handleDeleteReminder = async (id) => {
    try {
      await api.deleteReminder(accessToken, id);
      await loadData();
    } catch (err) {
      setError(err.message || 'Failed to delete reminder.');
    }
  };

  const handleMarkRead = async (id) => {
    try {
      await api.markNotificationRead(accessToken, id);
      await loadData();
    } catch (err) {
      setError(err.message || 'Failed to mark notification read.');
    }
  };

  const todayIso = toIsoDate(new Date());
  const headerLabel =
    viewMode === 'month'
      ? anchorDate.toLocaleDateString('en-US', { month: 'long', year: 'numeric' })
      : viewMode === 'week'
        ? `${range.start.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })} – ${range.end.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}`
        : anchorDate.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' });

  const unreadCount = notifications.filter((n) => n.status !== 'read').length;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <CalendarIcon className="h-5 w-5 text-brand-600 dark:text-brand-400" />
            <h2 className="text-xl font-bold tracking-tight text-slate-900 dark:text-white">
              Calendar &amp; Reminders
            </h2>
          </div>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Tap any date to add a task or note — tasks, habits, and reminders in one view.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {['day', 'week', 'month'].map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => setViewMode(m)}
              className={`rounded-xl border px-3 py-1.5 text-xs font-semibold capitalize transition ${
                viewMode === m
                  ? 'border-brand-600 bg-brand-600 text-white'
                  : 'border-slate-200 bg-white text-slate-600 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300'
              }`}
            >
              {m}
            </button>
          ))}
        </div>
      </div>

      {/* Navigation Strip */}
      <div className="lakshya-card flex items-center justify-between px-4 py-3">
        <button type="button" onClick={() => shiftAnchor(-1)} className="rounded-lg p-1.5 hover:bg-slate-100 dark:hover:bg-slate-800">
          <ChevronLeft className="h-5 w-5" />
        </button>
        <div className="flex items-center gap-3">
          <h3 className="text-sm font-semibold text-slate-900 dark:text-white sm:text-base">
            {headerLabel}
          </h3>
          <button
            type="button"
            onClick={() => setAnchorDate(new Date())}
            className="rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300"
          >
            Today
          </button>
        </div>
        <button type="button" onClick={() => shiftAnchor(1)} className="rounded-lg p-1.5 hover:bg-slate-100 dark:hover:bg-slate-800">
          <ChevronRight className="h-5 w-5" />
        </button>
      </div>

      {toast && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm font-medium text-emerald-800 dark:border-emerald-900/60 dark:bg-emerald-950/40 dark:text-emerald-300">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{toast}</span>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Calendar Grid */}
      {loading ? (
        <LoadingSpinner label="Loading schedule..." />
      ) : (
        <div className="lakshya-card w-full max-w-full overflow-x-auto p-3 sm:p-4">
          {viewMode !== 'day' && (
            <div className="mb-2 grid min-w-[640px] grid-cols-7 text-center text-[11px] font-semibold uppercase text-slate-400">
              {['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].map((d) => (
                <div key={d}>{d}</div>
              ))}
            </div>
          )}

          <div
            className={
              viewMode === 'day'
                ? 'space-y-2'
                : 'grid min-w-[640px] grid-cols-7 gap-1.5'
            }
          >
            {daysList.map((day) => {
              const iso = toIsoDate(day);
              const dayEvents = eventsByDate[iso] || [];
              const isToday = iso === todayIso;
              const isCurrentMonth = day.getMonth() === anchorDate.getMonth();

              return (
                <div
                  key={iso}
                  role="button"
                  tabIndex={0}
                  onClick={() => setSelectedDateIso(iso)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      setSelectedDateIso(iso);
                    }
                  }}
                  aria-label={`Add task or note for ${iso}`}
                  className={`group cursor-pointer rounded-xl border p-2 text-left transition hover:border-brand-400 hover:bg-brand-50/20 focus:outline-none focus:ring-2 focus:ring-brand-500/30 ${
                    viewMode === 'day' ? 'min-h-[160px]' : 'min-h-[96px]'
                  } ${
                    isToday
                      ? 'border-brand-500 bg-brand-50/30 dark:bg-brand-950/20'
                      : 'border-slate-100 bg-white dark:border-slate-800/80 dark:bg-slate-900/50'
                  } ${viewMode === 'month' && !isCurrentMonth ? 'opacity-45' : ''}`}
                >
                  <div className="mb-1.5 flex items-center justify-between gap-1">
                    <p className={`text-xs font-semibold ${isToday ? 'text-brand-600 dark:text-brand-400' : 'text-slate-600 dark:text-slate-300'}`}>
                      {viewMode === 'day' ? iso : day.getDate()}
                    </p>
                    <span className="inline-flex items-center gap-0.5 rounded-md bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-500 transition group-hover:bg-brand-100 group-hover:text-brand-700 dark:bg-slate-800 dark:text-slate-400 dark:group-hover:bg-brand-950 dark:group-hover:text-brand-300">
                      <Plus className="h-3 w-3" />
                      {viewMode === 'day' && <span>Add</span>}
                    </span>
                  </div>
                  <div className="space-y-1">
                    {dayEvents.map((ev) => (
                      <div
                        key={ev.id}
                        className={`truncate rounded-md border px-1.5 py-0.5 text-[10px] font-medium ${
                          ev.status === 'completed' ? 'opacity-55 line-through' : ''
                        } ${EVENT_COLORS[ev.event_type] || EVENT_COLORS.task}`}
                        title={`${ev.event_type}: ${ev.title} (${ev.status})`}
                      >
                        {ev.title}
                      </div>
                    ))}
                    {viewMode === 'day' && dayEvents.length === 0 && (
                      <p className="text-xs text-slate-400">Tap anywhere here to add a task or note.</p>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Reminders & Notification Inbox */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="lakshya-card space-y-4 p-5">
          <div className="flex items-center gap-2">
            <Bell className="h-4 w-4 text-amber-500" />
            <h3 className="text-base font-semibold text-slate-900 dark:text-white">
              Schedule a Reminder
            </h3>
          </div>

          <form onSubmit={handleCreateReminder} className="space-y-3">
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
              <select className="lakshya-input" value={remType} onChange={(e) => setRemType(e.target.value)}>
                {REMINDER_TYPES.map((t) => (
                  <option key={t.value} value={t.value}>
                    {t.label}
                  </option>
                ))}
              </select>
              <select className="lakshya-input" value={remTaskId} onChange={(e) => setRemTaskId(e.target.value)}>
                <option value="">Optional linked task...</option>
                {tasks.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.title}
                  </option>
                ))}
              </select>
            </div>
            <input
              type="datetime-local"
              className="lakshya-input"
              value={remAt}
              onChange={(e) => setRemAt(e.target.value)}
              required
            />
            <input
              className="lakshya-input"
              placeholder="Reminder note (e.g. Review daily plan)"
              value={remMessage}
              onChange={(e) => setRemMessage(e.target.value)}
            />
            <button type="submit" disabled={creatingRem} className="lakshya-btn-primary">
              <Plus className="h-4 w-4" />
              {creatingRem ? 'Scheduling...' : 'Add Reminder'}
            </button>
          </form>

          <div className="space-y-2 border-t border-slate-100 pt-3 dark:border-slate-800">
            {reminders.length === 0 ? (
              <p className="text-xs text-slate-400">No reminders scheduled yet.</p>
            ) : (
              reminders.map((r) => (
                <div key={r.id} className="flex items-center justify-between gap-2 rounded-xl border border-slate-100 px-3 py-2 text-xs dark:border-slate-800">
                  <div className="min-w-0">
                    <p className="truncate font-semibold text-slate-800 dark:text-slate-200">
                      {r.message || r.reminder_type.replace(/_/g, ' ')}
                    </p>
                    <p className="text-slate-500">
                      {new Date(r.remind_at).toLocaleString()} · <span className="capitalize">{r.status}</span>
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleDeleteReminder(r.id)}
                    className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>
        </section>

        <section className="lakshya-card space-y-4 p-5">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-semibold text-slate-900 dark:text-white">
              Notification Inbox
            </h3>
            <span className="rounded-full bg-brand-50 px-2.5 py-0.5 text-[11px] font-semibold text-brand-700 dark:bg-brand-950/60 dark:text-brand-300">
              {unreadCount} unread
            </span>
          </div>

          {notifications.length === 0 ? (
            <p className="text-xs text-slate-400">
              Due reminders automatically appear here as in-app notifications.
            </p>
          ) : (
            <div className="space-y-2">
              {notifications.map((n) => (
                <div
                  key={n.id}
                  className={`flex items-start justify-between gap-2 rounded-xl border px-3.5 py-2.5 text-xs ${
                    n.status === 'read'
                      ? 'border-slate-100 opacity-65 dark:border-slate-800'
                      : 'border-brand-200 bg-brand-50/40 dark:border-brand-900/60 dark:bg-brand-950/20'
                  }`}
                >
                  <div>
                    <p className="font-semibold text-slate-900 dark:text-white">{n.title}</p>
                    <p className="mt-0.5 text-slate-600 dark:text-slate-300">{n.body}</p>
                  </div>
                  {n.status !== 'read' && (
                    <button
                      type="button"
                      onClick={() => handleMarkRead(n.id)}
                      className="shrink-0 font-semibold text-brand-600 hover:underline dark:text-brand-400"
                    >
                      Mark read
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>
      </div>

      <QuickDateModal
        dateIso={selectedDateIso}
        accessToken={accessToken}
        categories={categories}
        goals={goals}
        onClose={() => setSelectedDateIso('')}
        onCreated={async (message) => {
          showToast(message);
          await loadData();
        }}
      />
    </div>
  );
}
