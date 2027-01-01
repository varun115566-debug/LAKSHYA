import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  AlertCircle,
  CheckSquare,
  Plus,
  RefreshCw,
  Search,
} from 'lucide-react';
import { EmptyState } from '../components/common/EmptyState';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { useAuth } from '../context/AuthContext';
import { TaskItem } from '../features/tasks/TaskItem';
import { TaskModal } from '../features/tasks/TaskModal';
import { TASK_PRIORITIES, TASK_VIEWS } from '../features/tasks/taskConstants';
import { api } from '../services/apiClient';

const EMPTY_COPY = {
  today: {
    title: 'Nothing due today',
    description: 'Add a task with today’s deadline or pick something from your backlog.',
  },
  upcoming: {
    title: 'No upcoming tasks scheduled',
    description: 'Tasks with future deadlines will appear here so you can plan ahead.',
  },
  overdue: {
    title: 'You’re all caught up!',
    description: 'Zero overdue tasks right now. Great consistency.',
  },
  completed: {
    title: 'No completed tasks yet',
    description: 'Check off tasks as you finish them to build your completion history.',
  },
  all: {
    title: 'Create your first task',
    description: 'Start turning ambitions into concrete daily actions. Tasks persist in Supabase.',
  },
};

export function TasksPage() {
  const { accessToken, workspace, refreshWorkspace } = useAuth();
  const timezone = workspace?.profile?.timezone || 'UTC';

  const [view, setView] = useState('today');
  const [priorityFilter, setPriorityFilter] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [searchInput, setSearchInput] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  const [tasks, setTasks] = useState([]);
  const [counts, setCounts] = useState({
    today: 0,
    upcoming: 0,
    overdue: 0,
    completed: 0,
    all: 0,
    pending: 0,
    in_progress: 0,
    completion_pct: 0,
  });
  const [categories, setCategories] = useState([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busyId, setBusyId] = useState(null);

  const [quickTitle, setQuickTitle] = useState('');
  const [addingQuick, setAddingQuick] = useState(false);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingTask, setEditingTask] = useState(null);

  // Debounce search input slightly so typing feels crisp
  useEffect(() => {
    const timer = setTimeout(() => setSearchQuery(searchInput), 250);
    return () => clearTimeout(timer);
  }, [searchInput]);

  const categoryMap = useMemo(() => {
    const map = {};
    categories.forEach((cat) => {
      map[cat.id] = cat;
    });
    return map;
  }, [categories]);

  const loadCategories = useCallback(async () => {
    if (!accessToken) return;
    try {
      const data = await api.listCategories(accessToken);
      setCategories(data);
    } catch {
      // Categories error will not block task viewing
    }
  }, [accessToken]);

  const loadTasks = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError('');
    try {
      const data = await api.listTasks(accessToken, {
        view,
        priority: priorityFilter,
        categoryId: categoryFilter,
        search: searchQuery,
      });
      setTasks(data.tasks || []);
      if (data.counts) {
        setCounts(data.counts);
      }
    } catch (err) {
      setError(err.message || 'Failed to load tasks.');
    } finally {
      setLoading(false);
    }
  }, [accessToken, view, priorityFilter, categoryFilter, searchQuery]);

  useEffect(() => {
    loadCategories();
  }, [loadCategories]);

  useEffect(() => {
    loadTasks();
  }, [loadTasks]);

  const handleQuickAdd = async (e) => {
    e.preventDefault();
    const title = quickTitle.trim();
    if (!title) return;
    setAddingQuick(true);
    setError('');
    try {
      let dueAt = null;
      if (view === 'today') {
        const d = new Date();
        d.setHours(18, 0, 0, 0);
        dueAt = d.toISOString();
      } else if (view === 'upcoming') {
        const d = new Date();
        d.setDate(d.getDate() + 1);
        d.setHours(10, 0, 0, 0);
        dueAt = d.toISOString();
      }

      await api.createTask(accessToken, {
        title,
        priority: priorityFilter || 'medium',
        category_id: categoryFilter || null,
        due_at: dueAt,
      });
      setQuickTitle('');
      await Promise.all([loadTasks(), refreshWorkspace()]);
    } catch (err) {
      setError(err.message || 'Unable to add task.');
    } finally {
      setAddingQuick(false);
    }
  };

  const handleSaveTask = async (payload) => {
    if (editingTask?.id) {
      await api.updateTask(accessToken, editingTask.id, payload);
    } else {
      await api.createTask(accessToken, payload);
    }
    await Promise.all([loadTasks(), refreshWorkspace()]);
  };

  const handleToggleComplete = async (task) => {
    setBusyId(task.id);
    setError('');
    try {
      const nextStatus = task.status === 'completed' ? 'pending' : 'completed';
      await api.updateTask(accessToken, task.id, { status: nextStatus });
      await Promise.all([loadTasks(), refreshWorkspace()]);
    } catch (err) {
      setError(err.message || 'Failed to update task status.');
    } finally {
      setBusyId(null);
    }
  };

  const handleStatusChange = async (task, nextStatus) => {
    setBusyId(task.id);
    setError('');
    try {
      await api.updateTask(accessToken, task.id, { status: nextStatus });
      await Promise.all([loadTasks(), refreshWorkspace()]);
    } catch (err) {
      setError(err.message || 'Failed to update task status.');
    } finally {
      setBusyId(null);
    }
  };

  const handleDeleteTask = async (task) => {
    setBusyId(task.id);
    setError('');
    try {
      await api.deleteTask(accessToken, task.id);
      await Promise.all([loadTasks(), refreshWorkspace()]);
    } catch (err) {
      setError(err.message || 'Failed to delete task.');
    } finally {
      setBusyId(null);
    }
  };

  const openNewModal = () => {
    setEditingTask(null);
    setModalOpen(true);
  };

  const openEditModal = (task) => {
    setEditingTask(task);
    setModalOpen(true);
  };

  const emptyMeta = EMPTY_COPY[view] || EMPTY_COPY.all;

  return (
    <div className="w-full min-w-0 space-y-4 sm:space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="min-w-0">
          <h2 className="text-lg font-bold tracking-tight text-slate-900 dark:text-white sm:text-xl">
            Tasks
          </h2>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400 sm:text-sm">
            Organize daily actions, deadlines, priorities, and categories ({timezone}).
          </p>
        </div>

        <button type="button" onClick={openNewModal} className="lakshya-btn-primary w-full sm:w-auto">
          <Plus className="h-4 w-4" />
          New task
        </button>
      </div>

      {/* View Tabs */}
      <div className="-mx-3.5 flex gap-2 overflow-x-auto px-3.5 pb-1 sm:mx-0 sm:px-0">
        {TASK_VIEWS.map((tab) => {
          const active = view === tab.id;
          const count = counts[tab.id] ?? 0;
          const isOverdueAlert = tab.id === 'overdue' && count > 0;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => setView(tab.id)}
              className={`inline-flex shrink-0 items-center gap-2 rounded-xl border px-3.5 py-2 text-sm font-medium transition ${
                active
                  ? 'border-brand-600 bg-brand-600 text-white shadow-sm'
                  : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800'
              }`}
            >
              <span>{tab.label}</span>
              <span
                className={`rounded-full px-1.5 py-0.5 text-[11px] font-semibold leading-none ${
                  active
                    ? 'bg-white/20 text-white'
                    : isOverdueAlert
                      ? 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300'
                      : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'
                }`}
              >
                {count}
              </span>
            </button>
          );
        })}
      </div>

      {/* Quick Add + Filters */}
      <div className="lakshya-card space-y-4 p-4 sm:p-5">
        <form onSubmit={handleQuickAdd} className="flex flex-col gap-2.5 sm:flex-row">
          <input
            type="text"
            className="lakshya-input flex-1"
            placeholder={
              view === 'today'
                ? 'Quick add a task due today...'
                : view === 'upcoming'
                  ? 'Quick add a task due tomorrow...'
                  : 'Quick add a task...'
            }
            value={quickTitle}
            onChange={(e) => setQuickTitle(e.target.value)}
            maxLength={200}
            disabled={addingQuick}
          />
          <button
            type="submit"
            className="lakshya-btn-secondary shrink-0"
            disabled={addingQuick || !quickTitle.trim()}
          >
            <Plus className="h-4 w-4" />
            {addingQuick ? 'Adding...' : 'Quick add'}
          </button>
        </form>

        <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              className="lakshya-input pl-9"
              placeholder="Search tasks..."
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
            />
          </div>

          <select
            aria-label="Filter by priority"
            className="lakshya-input"
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value)}
          >
            <option value="">All priorities</option>
            {TASK_PRIORITIES.map((p) => (
              <option key={p.value} value={p.value}>
                {p.label} priority
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by category"
            className="lakshya-input"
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
      </div>

      {/* Error State */}
      {error && (
        <div className="flex flex-col justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-sm text-rose-800 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-200 sm:flex-row sm:items-center">
          <div className="flex items-start gap-2.5">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
          <button
            type="button"
            onClick={loadTasks}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-white px-3 py-1.5 text-xs font-semibold text-rose-800 shadow-sm hover:bg-rose-100 dark:bg-rose-900/50 dark:text-rose-100"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Retry
          </button>
        </div>
      )}

      {/* Task List */}
      {loading ? (
        <LoadingSpinner label="Loading your tasks..." />
      ) : tasks.length === 0 ? (
        <EmptyState
          icon={CheckSquare}
          title={emptyMeta.title}
          description={emptyMeta.description}
          action={
            <button type="button" onClick={openNewModal} className="lakshya-btn-primary">
              <Plus className="h-4 w-4" />
              Create task
            </button>
          }
        />
      ) : (
        <div className="space-y-3">
          {tasks.map((task) => (
            <TaskItem
              key={task.id}
              task={task}
              category={task.category_id ? categoryMap[task.category_id] : null}
              timezone={timezone}
              busy={busyId === task.id}
              onToggleComplete={handleToggleComplete}
              onStatusChange={handleStatusChange}
              onEdit={openEditModal}
              onDelete={handleDeleteTask}
            />
          ))}
        </div>
      )}

      <TaskModal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        onSave={handleSaveTask}
        task={editingTask}
        categories={categories}
        defaultView={view}
      />
    </div>
  );
}
