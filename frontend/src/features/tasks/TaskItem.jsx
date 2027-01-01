import { Calendar, Check, Clock, Pencil, Trash2 } from 'lucide-react';
import {
  TASK_STATUSES,
  formatDueDate,
  getPriorityMeta,
  isTaskOverdue,
} from './taskConstants';

export function TaskItem({
  task,
  category,
  timezone,
  onToggleComplete,
  onStatusChange,
  onEdit,
  onDelete,
  busy = false,
}) {
  const isCompleted = task.status === 'completed';
  const isCancelled = task.status === 'cancelled';
  const priorityMeta = getPriorityMeta(task.priority);
  const dueText = formatDueDate(task.due_at, timezone);
  const overdue = isTaskOverdue(task, timezone);

  return (
    <div
      className={`group flex flex-col gap-3 rounded-2xl border p-4 transition sm:flex-row sm:items-start sm:justify-between ${
        isCompleted
          ? 'border-slate-200/60 bg-slate-50/70 dark:border-slate-800/70 dark:bg-slate-900/40'
          : overdue
            ? 'border-rose-200/80 bg-white dark:border-rose-900/50 dark:bg-slate-900'
            : 'border-slate-200/80 bg-white hover:border-slate-300 dark:border-slate-800 dark:bg-slate-900 dark:hover:border-slate-700'
      }`}
    >
      <div className="flex min-w-0 flex-1 items-start gap-3">
        <button
          type="button"
          disabled={busy}
          onClick={() => onToggleComplete(task)}
          aria-label={isCompleted ? `Reopen ${task.title}` : `Complete ${task.title}`}
          className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md border transition ${
            isCompleted
              ? 'border-emerald-500 bg-emerald-500 text-white'
              : 'border-slate-300 bg-white hover:border-brand-500 dark:border-slate-600 dark:bg-slate-950'
          } disabled:opacity-50`}
        >
          {isCompleted && <Check className="h-3.5 w-3.5 stroke-[3]" />}
        </button>

        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h4
              className={`text-sm font-semibold ${
                isCompleted || isCancelled
                  ? 'text-slate-400 line-through dark:text-slate-500'
                  : 'text-slate-900 dark:text-slate-100'
              }`}
            >
              {task.title}
            </h4>
            <span
              className={`inline-flex items-center rounded-full px-2 py-0.5 text-[11px] font-semibold ring-1 ring-inset ${priorityMeta.badge}`}
            >
              {priorityMeta.label}
            </span>
          </div>

          {task.description && (
            <p className="mt-1 line-clamp-2 text-xs text-slate-500 dark:text-slate-400">
              {task.description}
            </p>
          )}

          <div className="mt-2.5 flex flex-wrap items-center gap-x-3 gap-y-1.5 text-xs">
            {category && (
              <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-2.5 py-0.5 font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                <span
                  className="h-2 w-2 rounded-full"
                  style={{ backgroundColor: category.color || '#4F46E5' }}
                />
                {category.name}
              </span>
            )}

            {dueText && (
              <span
                className={`inline-flex items-center gap-1 font-medium ${
                  overdue
                    ? 'text-rose-600 dark:text-rose-400'
                    : 'text-slate-500 dark:text-slate-400'
                }`}
              >
                <Calendar className="h-3.5 w-3.5" />
                {overdue ? `Overdue · ${dueText}` : dueText}
              </span>
            )}

            {task.estimated_minutes != null && (
              <span className="inline-flex items-center gap-1 text-slate-500 dark:text-slate-400">
                <Clock className="h-3.5 w-3.5" />
                {task.estimated_minutes} min
              </span>
            )}
          </div>
        </div>
      </div>

      {/* Controls */}
      <div className="flex flex-wrap items-center gap-2 pl-8 sm:shrink-0 sm:flex-nowrap sm:pl-0">
        {onStatusChange && (
          <select
            aria-label={`Change status for ${task.title}`}
            value={task.status}
            disabled={busy}
            onChange={(e) => onStatusChange(task, e.target.value)}
            className="min-w-0 flex-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 focus:border-brand-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 sm:flex-none sm:px-2 sm:py-1"
          >
            {TASK_STATUSES.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </select>
        )}

        {onEdit && (
          <button
            type="button"
            disabled={busy}
            onClick={() => onEdit(task)}
            aria-label={`Edit ${task.title}`}
            className="flex h-9 w-9 items-center justify-center rounded-lg text-slate-400 transition hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800 dark:hover:text-slate-200 sm:h-8 sm:w-8"
          >
            <Pencil className="h-4 w-4" />
          </button>
        )}

        {onDelete && (
          <button
            type="button"
            disabled={busy}
            onClick={() => onDelete(task)}
            aria-label={`Delete ${task.title}`}
            className="flex h-9 w-9 items-center justify-center rounded-lg text-slate-400 transition hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-950/40 dark:hover:text-rose-400 sm:h-8 sm:w-8"
          >
            <Trash2 className="h-4 w-4" />
          </button>
        )}
      </div>
    </div>
  );
}
