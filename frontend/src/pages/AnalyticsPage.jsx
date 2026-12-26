import { useCallback, useEffect, useState } from 'react';
import { AlertCircle, BarChart3, Repeat, Target } from 'lucide-react';
import { EmptyState } from '../components/common/EmptyState';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/apiClient';

export function AnalyticsPage() {
  const { accessToken } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadAnalytics = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError('');
    try {
      const res = await api.getAnalyticsSummary(accessToken);
      setData(res);
    } catch (err) {
      setError(err.message || 'Failed to load analytics.');
    } finally {
      setLoading(false);
    }
  }, [accessToken]);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  if (loading) {
    return <LoadingSpinner label="Calculating real-time analytics..." />;
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold tracking-tight text-slate-900 dark:text-white">
          Analytics &amp; Reports
        </h2>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Real metrics computed from your Supabase tasks, goals, and recurring occurrences (
          {data?.timezone || 'UTC'}).
        </p>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {data && (
        <>
          {/* KPI Cards */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <div className="lakshya-card p-5">
              <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                Daily Completion
              </p>
              <p className="mt-2 text-3xl font-bold text-slate-900 dark:text-white">
                {data.today_pct}%
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                {data.today_completed} / {data.today_total} due today
              </p>
            </div>

            <div className="lakshya-card p-5">
              <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                Weekly Completion (7d)
              </p>
              <p className="mt-2 text-3xl font-bold text-slate-900 dark:text-white">
                {data.week_pct}%
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                {data.week_completed} / {data.week_total} tasks
              </p>
            </div>

            <div className="lakshya-card p-5">
              <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                Monthly Completion (30d)
              </p>
              <p className="mt-2 text-3xl font-bold text-slate-900 dark:text-white">
                {data.month_pct}%
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                {data.month_completed} / {data.month_total} tasks
              </p>
            </div>

            <div className="lakshya-card p-5">
              <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                Recurring Consistency
              </p>
              <p className="mt-2 text-3xl font-bold text-emerald-600 dark:text-emerald-400">
                {data.recurring_consistency_pct}%
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Overall goal progress: {data.overall_goal_progress_pct}%
              </p>
            </div>
          </div>

          {/* 7-Day Task Completion Bar Chart */}
          <section className="lakshya-card p-6">
            <div className="mb-5 flex items-center gap-2">
              <BarChart3 className="h-4 w-4 text-brand-600 dark:text-brand-400" />
              <h3 className="text-base font-semibold text-slate-900 dark:text-white">
                7-Day Task Completion Trend
              </h3>
            </div>
            <div className="grid grid-cols-7 items-end gap-2 sm:gap-4" style={{ height: '180px' }}>
              {(data.daily_trend || []).map((pt) => {
                const heightPct = Math.max(pt.total_due > 0 ? 8 : 2, pt.completion_pct);
                return (
                  <div key={pt.date} className="flex h-full flex-col items-center justify-end gap-2">
                    <span className="text-[11px] font-semibold text-slate-600 dark:text-slate-300">
                      {pt.total_due > 0 ? `${pt.completion_pct}%` : '—'}
                    </span>
                    <div className="relative flex w-full max-w-[44px] flex-1 items-end overflow-hidden rounded-t-xl bg-slate-100 dark:bg-slate-800">
                      <div
                        className="w-full rounded-t-xl bg-brand-600 transition-all duration-300"
                        style={{ height: `${heightPct}%` }}
                        title={`${pt.completed}/${pt.total_due} completed`}
                      />
                    </div>
                    <span className="text-[10px] font-medium text-slate-500 dark:text-slate-400">
                      {pt.date.slice(5)}
                    </span>
                  </div>
                );
              })}
            </div>
          </section>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            {/* Goal Progress */}
            <section className="lakshya-card p-6">
              <div className="mb-4 flex items-center gap-2">
                <Target className="h-4 w-4 text-brand-600 dark:text-brand-400" />
                <h3 className="text-base font-semibold text-slate-900 dark:text-white">
                  Goal Progress
                </h3>
              </div>
              {data.goal_progress.length === 0 ? (
                <EmptyState
                  title="No goals tracked yet"
                  description="Create goals to see live progress breakdowns here."
                />
              ) : (
                <div className="space-y-4">
                  {data.goal_progress.map((g) => (
                    <div key={g.id}>
                      <div className="mb-1 flex items-center justify-between text-sm">
                        <span className="truncate font-medium text-slate-800 dark:text-slate-200">
                          {g.title}
                        </span>
                        <span className="text-xs font-semibold text-slate-600 dark:text-slate-300">
                          {g.progress_pct}% ({g.subgoals_count}/8 pillars)
                        </span>
                      </div>
                      <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                        <div
                          className="h-full rounded-full bg-brand-600"
                          style={{ width: `${Math.min(100, Math.max(0, g.progress_pct))}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>

            {/* Habit Consistency */}
            <section className="lakshya-card p-6">
              <div className="mb-4 flex items-center gap-2">
                <Repeat className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
                <h3 className="text-base font-semibold text-slate-900 dark:text-white">
                  Recurring Action Consistency
                </h3>
              </div>
              {data.habits.length === 0 ? (
                <EmptyState
                  title="No recurring habits yet"
                  description="Set up daily or weekly habits under Habits to track consistency."
                />
              ) : (
                <div className="space-y-4">
                  {data.habits.map((h) => (
                    <div key={h.task_id}>
                      <div className="mb-1 flex items-center justify-between text-sm">
                        <span className="truncate font-medium text-slate-800 dark:text-slate-200">
                          {h.title}
                        </span>
                        <span className="text-xs font-semibold text-emerald-600 dark:text-emerald-400">
                          {h.consistency_pct}% ({h.completed}/{h.eligible_total})
                        </span>
                      </div>
                      <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                        <div
                          className="h-full rounded-full bg-emerald-500"
                          style={{ width: `${Math.min(100, Math.max(0, h.consistency_pct))}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>
          </div>
        </>
      )}
    </div>
  );
}
