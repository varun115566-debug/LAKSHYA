import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  CheckSquare,
  Clock,
  Grid3X3,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Target,
} from 'lucide-react';
import { EmptyState } from '../components/common/EmptyState';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { useAuth } from '../context/AuthContext';
import { TaskItem } from '../features/tasks/TaskItem';
import { api } from '../services/apiClient';
import { getGreeting } from '../utils/dateUtils';

const PRIORITY_ORDER = { high: 0, medium: 1, low: 2 };

export function DashboardPage() {
  const { workspace, workspaceError, apiOnline, user, accessToken, refreshWorkspace } = useAuth();

  const fullName = workspace?.profile?.full_name?.trim();
  const displayName = fullName || user?.email?.split('@')[0] || 'there';
  const timezone = workspace?.profile?.timezone || 'UTC';
  const greeting = getGreeting(timezone);

  const [pendingTasks, setPendingTasks] = useState([]);
  const [categories, setCategories] = useState([]);
  const [goalSummary, setGoalSummary] = useState({ overall_progress_pct: 0, active_count: 0 });
  const [masterChart, setMasterChart] = useState(null);
  const [approvedPlan, setApprovedPlan] = useState(null);
  const [taskCounts, setTaskCounts] = useState({
    today: 0,
    upcoming: 0,
    overdue: 0,
    completed: 0,
    all: 0,
    pending: 0,
    in_progress: 0,
    completion_pct: 0,
  });
  const [loadingTasks, setLoadingTasks] = useState(true);
  const [taskActionError, setTaskActionError] = useState('');
  const [busyId, setBusyId] = useState(null);

  const categoryMap = useMemo(() => {
    const map = {};
    categories.forEach((cat) => {
      map[cat.id] = cat;
    });
    return map;
  }, [categories]);

  const loadDashboardTasks = useCallback(async () => {
    if (!accessToken) return;
    setLoadingTasks(true);
    try {
      const [allRes, catRes, goalRes, masterRes, planRes] = await Promise.all([
        api.listTasks(accessToken, { view: 'all' }),
        api.listCategories(accessToken),
        api.listGoals(accessToken),
        api.getMasterChart(accessToken),
        api.getDailyPlan(accessToken).catch(() => null),
      ]);
      const allTasks = allRes.tasks || [];
      const activePending = allTasks
        .filter((task) => task.status !== 'completed' && task.status !== 'cancelled')
        .sort((a, b) => {
          const aTime = a.due_at ? new Date(a.due_at).getTime() : Number.POSITIVE_INFINITY;
          const bTime = b.due_at ? new Date(b.due_at).getTime() : Number.POSITIVE_INFINITY;
          if (aTime !== bTime) return aTime - bTime;
          const aPri = PRIORITY_ORDER[a.priority] ?? 1;
          const bPri = PRIORITY_ORDER[b.priority] ?? 1;
          return aPri - bPri;
        });

      setPendingTasks(activePending);
      setCategories(catRes || []);
      setGoalSummary({
        overall_progress_pct: goalRes?.overall_progress_pct || 0,
        active_count: goalRes?.active_count || 0,
      });
      setMasterChart(masterRes || null);
      setApprovedPlan(planRes && planRes.status === 'approved' ? planRes : null);
      if (allRes.counts) {
        setTaskCounts(allRes.counts);
      }
    } catch {
      // Top-level workspace error banner handles API connectivity issues
    } finally {
      setLoadingTasks(false);
    }
  }, [accessToken]);

  useEffect(() => {
    loadDashboardTasks();
  }, [loadDashboardTasks]);

  const handleToggleComplete = async (task) => {
    setBusyId(task.id);
    setTaskActionError('');
    try {
      const nextStatus = task.status === 'completed' ? 'pending' : 'completed';
      await api.updateTask(accessToken, task.id, { status: nextStatus });
      await Promise.all([loadDashboardTasks(), refreshWorkspace()]);
    } catch (err) {
      setTaskActionError(err.message || 'Failed to update task status.');
    } finally {
      setBusyId(null);
    }
  };

  const statCards = [
    {
      label: 'Pending Tasks',
      value: pendingTasks.length,
      hint: `${taskCounts.today} due today`,
      icon: Clock,
      accent: 'text-brand-600 bg-brand-50 dark:bg-brand-950/60 dark:text-brand-300',
    },
    {
      label: 'Completed Tasks',
      value: taskCounts.completed,
      hint: `${taskCounts.all} total tasks`,
      icon: CheckSquare,
      accent: 'text-emerald-600 bg-emerald-50 dark:bg-emerald-950/60 dark:text-emerald-300',
    },
    {
      label: 'Overdue Tasks',
      value: taskCounts.overdue,
      hint: taskCounts.overdue > 0 ? 'Needs attention' : 'On track',
      icon: AlertTriangle,
      accent:
        taskCounts.overdue > 0
          ? 'text-rose-600 bg-rose-50 dark:bg-rose-950/60 dark:text-rose-300'
          : 'text-slate-600 bg-slate-100 dark:bg-slate-800 dark:text-slate-300',
    },
    {
      label: 'Daily Completion',
      value: `${taskCounts.completion_pct}%`,
      hint: 'Tasks due today',
      icon: Target,
      accent: 'text-sky-600 bg-sky-50 dark:bg-sky-950/60 dark:text-sky-300',
    },
  ];

  const foundationItems = [
    { label: 'Supabase Authentication & RLS isolation', done: true },
    { label: 'Profile, timezone & category management', done: true },
    { label: 'Task management (Today, Upcoming, Overdue)', done: true },
    { label: '9×9 Mandala Life Chart & Goal management', done: true },
    { label: 'Recurring actions, Analytics & Notes', done: true },
    { label: 'AI Daily Planner & Accountability Coach', done: true },
  ];

  return (
    <div className="space-y-6">
      {/* Greeting Header Card */}
      <section className="lakshya-card p-6 sm:p-7">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm font-medium text-brand-600 dark:text-brand-400">
              {greeting}, {displayName}
            </p>
            <h2 className="mt-1 text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
              Focus on what moves you forward today
            </h2>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              Your Goals. Your Actions. Your Progress. — LAKSHYA v1.0.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${
                apiOnline
                  ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300'
                  : 'bg-amber-50 text-amber-700 dark:bg-amber-950/50 dark:text-amber-300'
              }`}
            >
              <ShieldCheck className="h-3.5 w-3.5" />
              {apiOnline ? 'API & RLS Connected' : 'API Check Pending'}
            </span>
            <Link to="/tasks" className="lakshya-btn-primary py-1.5 text-xs">
              Manage Tasks
            </Link>
          </div>
        </div>

        {/* Daily Progress Bar */}
        <div className="mt-5">
          <div className="mb-1.5 flex items-center justify-between text-xs font-medium">
            <span className="text-slate-500 dark:text-slate-400">Today&apos;s completion rate</span>
            <span className="text-slate-800 dark:text-slate-200">{taskCounts.completion_pct}%</span>
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
            <div
              className="h-full rounded-full bg-brand-600 transition-all duration-300"
              style={{ width: `${Math.min(100, Math.max(0, taskCounts.completion_pct))}%` }}
            />
          </div>
        </div>

        {taskActionError && (
          <div className="mt-4 flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-300">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>{taskActionError}</span>
          </div>
        )}

        {workspaceError && (
          <div className="mt-4 flex flex-col justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-sm text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-200 sm:flex-row sm:items-center">
            <div className="flex items-start gap-2.5">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>
                Unable to reach the FastAPI backend: <strong>{workspaceError}</strong>
              </span>
            </div>
            <button
              type="button"
              onClick={() => {
                refreshWorkspace();
                loadDashboardTasks();
              }}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-white px-3 py-1.5 text-xs font-semibold text-amber-900 shadow-sm hover:bg-amber-100 dark:bg-amber-900/50 dark:text-amber-100"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Retry
            </button>
          </div>
        )}
      </section>

      {/* Live Metric Cards */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {statCards.map(({ label, value, hint, icon: Icon, accent }) => (
          <div key={label} className="lakshya-card p-5">
            <div className="flex items-center justify-between">
              <p className="text-sm font-medium text-slate-500 dark:text-slate-400">{label}</p>
              <div className={`flex h-9 w-9 items-center justify-center rounded-xl ${accent}`}>
                <Icon className="h-4 w-4" />
              </div>
            </div>
            <p className="mt-3 text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
              {value}
            </p>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{hint}</p>
          </div>
        ))}
      </section>

      {/* Main Dashboard Grid */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          {/* All Pending Tasks Prioritized by Deadline */}
          <div className="lakshya-card p-6">
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h3 className="text-base font-semibold text-slate-900 dark:text-white">
                  Pending Tasks ({pendingTasks.length})
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Sorted by earliest deadline first (overdue &amp; shortest deadlines at top, no-deadline tasks last).
                </p>
              </div>
              <Link
                to="/tasks"
                className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:text-brand-700 dark:text-brand-400"
              >
                Open Tasks <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>

            {loadingTasks ? (
              <LoadingSpinner label="Loading pending tasks..." />
            ) : pendingTasks.length === 0 ? (
              <EmptyState
                icon={CheckSquare}
                title="No pending tasks"
                description="You're all caught up! Head to Tasks to add your next action items."
                action={
                  <Link to="/tasks" className="lakshya-btn-secondary">
                    Add a task
                  </Link>
                }
              />
            ) : (
              <div className="space-y-2.5">
                {pendingTasks.map((task) => (
                  <TaskItem
                    key={task.id}
                    task={task}
                    category={task.category_id ? categoryMap[task.category_id] : null}
                    timezone={timezone}
                    busy={busyId === task.id}
                    onToggleComplete={handleToggleComplete}
                  />
                ))}
              </div>
            )}
          </div>

          {/* Live Master Life Chart Overview */}
          <div className="lakshya-card p-6">
            <div className="mb-4 flex items-center justify-between gap-2">
              <div>
                <h3 className="text-base font-semibold text-slate-900 dark:text-white">
                  Master Life Chart &amp; Goals
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  {goalSummary.active_count} active goal(s) · {goalSummary.overall_progress_pct}% overall goal progress
                </p>
              </div>
              <Link
                to="/life-chart"
                className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:text-brand-700 dark:text-brand-400"
              >
                Open 9×9 Chart <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>

            {masterChart ? (
              <div className="space-y-4">
                <div className="flex items-center justify-between rounded-xl bg-brand-50/70 px-4 py-3 dark:bg-brand-950/30">
                  <div>
                    <p className="text-xs font-medium text-brand-700 dark:text-brand-300">
                      {masterChart.center_label || masterChart.title}
                    </p>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400">
                      {masterChart.unique_entries_count} / 73 unique entries filled · {(masterChart.subgoals || []).length} / 8 pillars
                    </p>
                  </div>
                  <span className="text-lg font-bold text-brand-700 dark:text-brand-300">
                    {Number(masterChart.progress_pct || 0)}%
                  </span>
                </div>

                {(masterChart.subgoals || []).length > 0 && (
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    {masterChart.subgoals.map((sg) => (
                      <Link
                        key={sg.id}
                        to="/life-chart"
                        className="rounded-xl border border-slate-200/80 px-3.5 py-2.5 transition hover:border-brand-300 dark:border-slate-800 dark:hover:border-brand-700"
                      >
                        <div className="flex items-center justify-between text-xs font-semibold">
                          <span className="truncate text-slate-800 dark:text-slate-200">
                            {sg.title}
                          </span>
                          <span className="text-slate-500 dark:text-slate-400">
                            {Number(sg.progress_pct || 0)}%
                          </span>
                        </div>
                        <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                          <div
                            className="h-full rounded-full bg-brand-600 transition-all"
                            style={{ width: `${Math.min(100, Math.max(0, Number(sg.progress_pct || 0)))}%` }}
                          />
                        </div>
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            ) : (
              <EmptyState
                icon={Grid3X3}
                title="Open your 9×9 Master Life Chart"
                description="Define your 8 life pillars and 64 actionable steps to track progress automatically."
                action={
                  <Link to="/life-chart" className="lakshya-btn-secondary">
                    Open Life Chart
                  </Link>
                }
              />
            )}
          </div>
        </div>

        {/* Right Rail */}
        <div className="space-y-6">
          <div className="lakshya-card p-6">
            <h3 className="text-base font-semibold text-slate-900 dark:text-white">
              Build Roadmap
            </h3>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              Every module shipped real, tested, and backed by Supabase.
            </p>
            <ul className="mt-4 space-y-3">
              {foundationItems.map((item) => (
                <li key={item.label} className="flex items-start gap-2.5 text-sm">
                  {item.done ? (
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
                  ) : (
                    <span className="mt-1 h-3 w-3 shrink-0 rounded-full border-2 border-slate-300 dark:border-slate-600" />
                  )}
                  <div className="min-w-0 flex-1">
                    <p
                      className={
                        item.done
                          ? 'font-medium text-slate-800 dark:text-slate-200'
                          : 'text-slate-500 dark:text-slate-400'
                      }
                    >
                      {item.label}
                    </p>
                    {item.phase && (
                      <span className="text-[11px] font-medium text-brand-600 dark:text-brand-400">
                        {item.phase}
                      </span>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          </div>

          <div className="lakshya-card p-6">
            <div className="mb-3 flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-brand-600 dark:text-brand-400" />
                <h3 className="text-base font-semibold text-slate-900 dark:text-white">
                  Today&apos;s Approved Plan
                </h3>
              </div>
              <Link to="/ai-planner" className="text-xs font-semibold text-brand-600 hover:text-brand-700 dark:text-brand-400">
                Open Planner
              </Link>
            </div>
            {approvedPlan ? (
              <div className="space-y-2">
                <p className="text-xs text-slate-500 dark:text-slate-400">{approvedPlan.ai_summary}</p>
                <ul className="mt-2 space-y-1.5 text-xs">
                  {(approvedPlan.items || []).filter((i) => i.included !== false).map((item) => (
                    <li key={item.id} className="flex items-center justify-between rounded-lg bg-slate-50 px-2.5 py-1.5 dark:bg-slate-800/70">
                      <span className="truncate font-medium text-slate-800 dark:text-slate-200">{item.title}</span>
                      <span className="ml-2 shrink-0 text-slate-500">{item.duration_minutes}m</span>
                    </li>
                  ))}
                </ul>
              </div>
            ) : (
              <p className="text-xs text-slate-500 dark:text-slate-400">
                No approved plan for today yet. Generate, edit, and approve one in the AI Planner.
              </p>
            )}
          </div>
        </div>
      </section>
    </div>
  );
}
