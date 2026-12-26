import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  Calendar,
  CheckCircle2,
  Grid3X3,
  PauseCircle,
  Pencil,
  PlayCircle,
  Plus,
  Target,
  Trash2,
} from 'lucide-react';
import { EmptyState } from '../components/common/EmptyState';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { useAuth } from '../context/AuthContext';
import { GoalModal } from '../features/goals/GoalModal';
import { api } from '../services/apiClient';

const STATUS_BADGES = {
  active: 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300',
  paused: 'bg-amber-50 text-amber-700 dark:bg-amber-950/50 dark:text-amber-300',
  completed: 'bg-brand-50 text-brand-700 dark:bg-brand-950/50 dark:text-brand-300',
  archived: 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400',
};

export function GoalsPage() {
  const { accessToken, refreshWorkspace } = useAuth();

  const [goals, setGoals] = useState([]);
  const [summary, setSummary] = useState({
    overall_progress_pct: 0,
    active_count: 0,
    completed_count: 0,
    paused_count: 0,
  });
  const [categories, setCategories] = useState([]);
  const [statusFilter, setStatusFilter] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busyId, setBusyId] = useState(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingGoal, setEditingGoal] = useState(null);

  const categoryMap = useMemo(() => {
    const map = {};
    categories.forEach((cat) => {
      map[cat.id] = cat;
    });
    return map;
  }, [categories]);

  const loadData = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError('');
    try {
      const [goalRes, catRes] = await Promise.all([
        api.listGoals(accessToken, { status: statusFilter, categoryId: categoryFilter }),
        api.listCategories(accessToken),
      ]);
      setGoals(goalRes.goals || []);
      setSummary({
        overall_progress_pct: goalRes.overall_progress_pct || 0,
        active_count: goalRes.active_count || 0,
        completed_count: goalRes.completed_count || 0,
        paused_count: goalRes.paused_count || 0,
      });
      setCategories(catRes || []);
    } catch (err) {
      setError(err.message || 'Failed to load goals.');
    } finally {
      setLoading(false);
    }
  }, [accessToken, statusFilter, categoryFilter]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleSave = async (payload) => {
    if (editingGoal?.id) {
      await api.updateGoal(accessToken, editingGoal.id, payload);
    } else {
      await api.createGoal(accessToken, payload);
    }
    await Promise.all([loadData(), refreshWorkspace()]);
  };

  const handleQuickStatus = async (goal, nextStatus) => {
    setBusyId(goal.id);
    setError('');
    try {
      await api.updateGoal(accessToken, goal.id, { status: nextStatus });
      await loadData();
    } catch (err) {
      setError(err.message || 'Failed to update goal.');
    } finally {
      setBusyId(null);
    }
  };

  const handleDelete = async (goal) => {
    setBusyId(goal.id);
    setError('');
    try {
      await api.deleteGoal(accessToken, goal.id);
      await Promise.all([loadData(), refreshWorkspace()]);
    } catch (err) {
      setError(err.message || 'Failed to delete goal.');
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-slate-900 dark:text-white">
            Goals
          </h2>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Turn long-term ambitions into 8 supporting goals and 64 actionable steps.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Link to="/life-chart" className="lakshya-btn-secondary">
            <Grid3X3 className="h-4 w-4" />
            Master Life Chart
          </Link>
          <button
            type="button"
            onClick={() => {
              setEditingGoal(null);
              setModalOpen(true);
            }}
            className="lakshya-btn-primary"
          >
            <Plus className="h-4 w-4" />
            New goal
          </button>
        </div>
      </div>

      {/* Summary Strip */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <div className="lakshya-card p-4">
          <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Overall Progress</p>
          <p className="mt-1 text-2xl font-bold text-slate-900 dark:text-white">
            {summary.overall_progress_pct}%
          </p>
        </div>
        <div className="lakshya-card p-4">
          <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Active Goals</p>
          <p className="mt-1 text-2xl font-bold text-emerald-600 dark:text-emerald-400">
            {summary.active_count}
          </p>
        </div>
        <div className="lakshya-card p-4">
          <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Paused Goals</p>
          <p className="mt-1 text-2xl font-bold text-amber-600 dark:text-amber-400">
            {summary.paused_count}
          </p>
        </div>
        <div className="lakshya-card p-4">
          <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Completed Goals</p>
          <p className="mt-1 text-2xl font-bold text-brand-600 dark:text-brand-400">
            {summary.completed_count}
          </p>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-col gap-2.5 sm:flex-row">
        <select
          aria-label="Filter goals by status"
          className="lakshya-input sm:max-w-[200px]"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
        >
          <option value="">All statuses</option>
          <option value="active">Active</option>
          <option value="paused">Paused</option>
          <option value="completed">Completed</option>
          <option value="archived">Archived</option>
        </select>

        <select
          aria-label="Filter goals by category"
          className="lakshya-input sm:max-w-[220px]"
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
        >
          <option value="">All categories</option>
          {categories.map((cat) => (
            <option key={cat.id} value={cat.id}>
              {cat.name}
            </option>
          ))}
        </select>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <LoadingSpinner label="Loading your goals..." />
      ) : goals.length === 0 ? (
        <EmptyState
          icon={Target}
          title="No goals yet"
          description="Create your first long-term goal to automatically unlock its interactive 9×9 Mandala chart."
          action={
            <button
              type="button"
              onClick={() => {
                setEditingGoal(null);
                setModalOpen(true);
              }}
              className="lakshya-btn-primary"
            >
              <Plus className="h-4 w-4" />
              Create goal
            </button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {goals.map((goal) => {
            const category = goal.category_id ? categoryMap[goal.category_id] : null;
            const busy = busyId === goal.id;
            const progress = Number(goal.progress_pct || 0);

            return (
              <div key={goal.id} className="lakshya-card flex flex-col justify-between p-5">
                <div>
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span
                          className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold capitalize ${
                            STATUS_BADGES[goal.status] || STATUS_BADGES.active
                          }`}
                        >
                          {goal.status}
                        </span>
                        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-semibold capitalize text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                          {goal.priority}
                        </span>
                      </div>
                      <h3 className="mt-2 truncate text-base font-semibold text-slate-900 dark:text-white">
                        {goal.title}
                      </h3>
                    </div>
                  </div>

                  {goal.description && (
                    <p className="mt-1.5 line-clamp-2 text-sm text-slate-500 dark:text-slate-400">
                      {goal.description}
                    </p>
                  )}

                  <div className="mt-3 flex flex-wrap items-center gap-3 text-xs text-slate-500 dark:text-slate-400">
                    {category && (
                      <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-2.5 py-0.5 font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                        <span
                          className="h-2 w-2 rounded-full"
                          style={{ backgroundColor: category.color || '#4F46E5' }}
                        />
                        {category.name}
                      </span>
                    )}
                    {goal.target_date && (
                      <span className="inline-flex items-center gap-1">
                        <Calendar className="h-3.5 w-3.5" />
                        Target {goal.target_date}
                      </span>
                    )}
                  </div>

                  {/* Progress bar */}
                  <div className="mt-4">
                    <div className="mb-1 flex items-center justify-between text-xs font-medium">
                      <span className="text-slate-500 dark:text-slate-400">Progress</span>
                      <span className="font-semibold text-slate-900 dark:text-white">
                        {progress}%
                      </span>
                    </div>
                    <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                      <div
                        className="h-full rounded-full bg-brand-600 transition-all duration-300"
                        style={{ width: `${Math.min(100, Math.max(0, progress))}%` }}
                      />
                    </div>
                  </div>
                </div>

                {/* Actions */}
                <div className="mt-5 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3.5 dark:border-slate-800">
                  <Link
                    to={`/life-chart?goalId=${goal.id}`}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-brand-50 px-3 py-1.5 text-xs font-semibold text-brand-700 transition hover:bg-brand-100 dark:bg-brand-950/60 dark:text-brand-300 dark:hover:bg-brand-950"
                  >
                    <Grid3X3 className="h-3.5 w-3.5" />
                    Open 9×9 Chart
                  </Link>

                  <div className="flex items-center gap-1">
                    {goal.status === 'active' && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => handleQuickStatus(goal, 'paused')}
                        title="Pause goal"
                        className="flex h-8 w-8 items-center justify-center rounded-lg text-slate-400 hover:bg-amber-50 hover:text-amber-600 dark:hover:bg-amber-950/40"
                      >
                        <PauseCircle className="h-4 w-4" />
                      </button>
                    )}
                    {goal.status === 'paused' && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => handleQuickStatus(goal, 'active')}
                        title="Resume goal"
                        className="flex h-8 w-8 items-center justify-center rounded-lg text-slate-400 hover:bg-emerald-50 hover:text-emerald-600 dark:hover:bg-emerald-950/40"
                      >
                        <PlayCircle className="h-4 w-4" />
                      </button>
                    )}
                    {goal.status !== 'completed' && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => handleQuickStatus(goal, 'completed')}
                        title="Mark completed"
                        className="flex h-8 w-8 items-center justify-center rounded-lg text-slate-400 hover:bg-emerald-50 hover:text-emerald-600 dark:hover:bg-emerald-950/40"
                      >
                        <CheckCircle2 className="h-4 w-4" />
                      </button>
                    )}
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => {
                        setEditingGoal(goal);
                        setModalOpen(true);
                      }}
                      title="Edit goal"
                      className="flex h-8 w-8 items-center justify-center rounded-lg text-slate-400 hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800 dark:hover:text-slate-200"
                    >
                      <Pencil className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => handleDelete(goal)}
                      title="Delete goal"
                      className="flex h-8 w-8 items-center justify-center rounded-lg text-slate-400 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-950/40"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      <GoalModal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        onSave={handleSave}
        goal={editingGoal}
        categories={categories}
      />
    </div>
  );
}
