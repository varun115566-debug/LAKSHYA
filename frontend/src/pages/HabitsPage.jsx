import { useCallback, useEffect, useState } from 'react';
import {
  AlertCircle,
  Check,
  PauseCircle,
  PlayCircle,
  Plus,
  Repeat,
  StopCircle,
  X,
} from 'lucide-react';
import { EmptyState } from '../components/common/EmptyState';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/apiClient';

const DOW_LABELS = [
  { id: 0, label: 'Sun' },
  { id: 1, label: 'Mon' },
  { id: 2, label: 'Tue' },
  { id: 3, label: 'Wed' },
  { id: 4, label: 'Thu' },
  { id: 5, label: 'Fri' },
  { id: 6, label: 'Sat' },
];

const OCC_STYLES = {
  completed: 'border-emerald-300 bg-emerald-50 text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-300',
  missed: 'border-rose-300 bg-rose-50 text-rose-800 dark:border-rose-800 dark:bg-rose-950/50 dark:text-rose-300',
  skipped: 'border-slate-300 bg-slate-100 text-slate-600 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-400',
  pending: 'border-slate-200 bg-white text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200',
};

export function HabitsPage() {
  const { accessToken } = useAuth();
  const [habits, setHabits] = useState([]);
  const [availableTasks, setAvailableTasks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busyId, setBusyId] = useState(null);

  const [selectedTaskId, setSelectedTaskId] = useState('');
  const [frequency, setFrequency] = useState('daily');
  const [intervalValue, setIntervalValue] = useState(1);
  const [daysOfWeek, setDaysOfWeek] = useState([1, 3, 5]);
  const [startDate, setStartDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [creating, setCreating] = useState(false);

  const loadData = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError('');
    try {
      const [recRes, taskRes] = await Promise.all([
        api.listRecurring(accessToken),
        api.listTasks(accessToken, { view: 'all' }),
      ]);
      setHabits(recRes || []);
      const nonRecurring = (taskRes.tasks || []).filter(
        (t) => !t.recurrence_rule_id && t.status !== 'cancelled',
      );
      setAvailableTasks(nonRecurring);
    } catch (err) {
      setError(err.message || 'Failed to load recurring habits.');
    } finally {
      setLoading(false);
    }
  }, [accessToken]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const toggleDay = (id) => {
    setDaysOfWeek((prev) =>
      prev.includes(id) ? prev.filter((d) => d !== id) : [...prev, id].sort((a, b) => a - b),
    );
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!selectedTaskId) return;
    setCreating(true);
    setError('');
    try {
      await api.createRecurrence(accessToken, {
        task_id: selectedTaskId,
        frequency,
        interval_value: Number(intervalValue) || 1,
        days_of_week: frequency === 'weekly' ? daysOfWeek : [],
        start_date: startDate,
      });
      setSelectedTaskId('');
      await loadData();
    } catch (err) {
      setError(err.message || 'Failed to create recurrence rule.');
    } finally {
      setCreating(false);
    }
  };

  const handleRuleStatus = async (ruleId, nextStatus) => {
    setBusyId(ruleId);
    setError('');
    try {
      await api.updateRecurrenceRule(accessToken, ruleId, { status: nextStatus });
      await loadData();
    } catch (err) {
      setError(err.message || 'Failed to update recurrence rule.');
    } finally {
      setBusyId(null);
    }
  };

  const handleOccurrenceStatus = async (occ, nextStatus) => {
    setBusyId(occ.id);
    setError('');
    try {
      await api.updateOccurrence(accessToken, occ.id, { status: nextStatus });
      await loadData();
    } catch (err) {
      setError(err.message || 'Failed to update occurrence.');
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold tracking-tight text-slate-900 dark:text-white">
          Recurring Actions &amp; Habits
        </h2>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Each occurrence is tracked separately — completing today never closes the entire habit.
          Future dates are never counted as missed.
        </p>
      </div>

      {/* Create Recurrence Form */}
      <form onSubmit={handleCreate} className="lakshya-card space-y-4 p-5">
        <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
          Make a task recurring
        </h3>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
          <select
            className="lakshya-input md:col-span-2"
            value={selectedTaskId}
            onChange={(e) => setSelectedTaskId(e.target.value)}
            required
          >
            <option value="">Select an existing task...</option>
            {availableTasks.map((t) => (
              <option key={t.id} value={t.id}>
                {t.title}
              </option>
            ))}
          </select>

          <select
            className="lakshya-input"
            value={frequency}
            onChange={(e) => setFrequency(e.target.value)}
          >
            <option value="daily">Daily</option>
            <option value="weekly">Weekly</option>
          </select>

          <input
            type="date"
            className="lakshya-input"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            required
          />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3">
          {frequency === 'weekly' ? (
            <div className="flex flex-wrap items-center gap-1.5">
              {DOW_LABELS.map((d) => (
                <button
                  key={d.id}
                  type="button"
                  onClick={() => toggleDay(d.id)}
                  className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                    daysOfWeek.includes(d.id)
                      ? 'bg-brand-600 text-white'
                      : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'
                  }`}
                >
                  {d.label}
                </button>
              ))}
            </div>
          ) : (
            <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-400">
              Repeat every
              <input
                type="number"
                min={1}
                max={30}
                value={intervalValue}
                onChange={(e) => setIntervalValue(e.target.value)}
                className="lakshya-input w-16 py-1 text-center text-xs"
              />
              day(s)
            </label>
          )}

          <button
            type="submit"
            disabled={creating || !selectedTaskId}
            className="lakshya-btn-primary"
          >
            <Plus className="h-4 w-4" />
            {creating ? 'Creating...' : 'Set recurrence'}
          </button>
        </div>
      </form>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <LoadingSpinner label="Loading recurring habits..." />
      ) : habits.length === 0 ? (
        <EmptyState
          icon={Repeat}
          title="No recurring habits yet"
          description="Select any task above (for example, 'Exercise') to generate daily or weekly occurrences and track consistency automatically."
        />
      ) : (
        <div className="space-y-4">
          {habits.map((h) => {
            const rule = h.rule;
            return (
              <div key={h.task_id} className="lakshya-card p-5">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="text-base font-semibold text-slate-900 dark:text-white">
                        {h.task_title}
                      </h3>
                      <span className="rounded-full bg-brand-50 px-2.5 py-0.5 text-[11px] font-semibold capitalize text-brand-700 dark:bg-brand-950/60 dark:text-brand-300">
                        {rule.frequency}
                      </span>
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold capitalize ${
                          rule.status === 'active'
                            ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300'
                            : rule.status === 'paused'
                              ? 'bg-amber-50 text-amber-700 dark:bg-amber-950/50 dark:text-amber-300'
                              : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400'
                        }`}
                      >
                        {rule.status}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                      Consistency: <strong>{h.consistency_pct}%</strong> · {h.completed_count}{' '}
                      completed · {h.missed_count} missed · {h.pending_count} pending
                    </p>
                  </div>

                  <div className="flex items-center gap-1.5">
                    {rule.status === 'active' && (
                      <button
                        type="button"
                        disabled={busyId === rule.id}
                        onClick={() => handleRuleStatus(rule.id, 'paused')}
                        className="lakshya-btn-secondary py-1.5 text-xs"
                      >
                        <PauseCircle className="h-3.5 w-3.5" /> Pause
                      </button>
                    )}
                    {rule.status === 'paused' && (
                      <button
                        type="button"
                        disabled={busyId === rule.id}
                        onClick={() => handleRuleStatus(rule.id, 'active')}
                        className="lakshya-btn-secondary py-1.5 text-xs"
                      >
                        <PlayCircle className="h-3.5 w-3.5" /> Resume
                      </button>
                    )}
                    {rule.status !== 'stopped' && (
                      <button
                        type="button"
                        disabled={busyId === rule.id}
                        onClick={() => handleRuleStatus(rule.id, 'stopped')}
                        className="inline-flex items-center gap-1 rounded-xl px-2.5 py-1.5 text-xs font-medium text-rose-600 hover:bg-rose-50 dark:text-rose-400 dark:hover:bg-rose-950/40"
                      >
                        <StopCircle className="h-3.5 w-3.5" /> Stop
                      </button>
                    )}
                  </div>
                </div>

                {/* Occurrences Timeline */}
                <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-4 md:grid-cols-7">
                  {(h.occurrences || []).slice(0, 14).map((occ) => (
                    <div
                      key={occ.id}
                      className={`rounded-xl border p-2.5 text-center transition ${
                        OCC_STYLES[occ.status] || OCC_STYLES.pending
                      }`}
                    >
                      <p className="text-[11px] font-semibold">{occ.scheduled_date.slice(5)}</p>
                      <p className="mt-0.5 text-[10px] font-medium capitalize opacity-85">
                        {occ.status}
                      </p>
                      <div className="mt-2 flex items-center justify-center gap-1">
                        <button
                          type="button"
                          disabled={busyId === occ.id}
                          onClick={() =>
                            handleOccurrenceStatus(
                              occ,
                              occ.status === 'completed' ? 'pending' : 'completed',
                            )
                          }
                          title="Mark completed"
                          className="rounded p-1 hover:bg-black/10 dark:hover:bg-white/10"
                        >
                          <Check className="h-3 w-3" />
                        </button>
                        <button
                          type="button"
                          disabled={busyId === occ.id}
                          onClick={() =>
                            handleOccurrenceStatus(
                              occ,
                              occ.status === 'missed' ? 'pending' : 'missed',
                            )
                          }
                          title="Mark missed"
                          className="rounded p-1 hover:bg-black/10 dark:hover:bg-white/10"
                        >
                          <X className="h-3 w-3" />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
