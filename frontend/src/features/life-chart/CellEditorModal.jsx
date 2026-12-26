import { useEffect, useState } from 'react';
import { CheckSquare, Trash2, X } from 'lucide-react';

export function CellEditorModal({
  target,
  categories,
  onClose,
  onSaveCenter,
  onSaveSubgoal,
  onDeleteSubgoal,
  onSaveAction,
  onDeleteAction,
  onCreateTaskFromAction,
}) {
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [categoryId, setCategoryId] = useState('');
  const [status, setStatus] = useState('active');
  const [actionType, setActionType] = useState('one_time');
  const [isCompleted, setIsCompleted] = useState(false);
  const [taskPriority, setTaskPriority] = useState('medium');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!target) return;
    setError('');
    setTaskPriority('medium');

    if (target.kind === 'center') {
      setTitle(target.chart?.center_label || target.chart?.title || '');
      setDescription(target.chart?.description || '');
    } else if (target.kind === 'subgoal') {
      setTitle(target.subgoal?.title || '');
      setDescription(target.subgoal?.description || '');
      setCategoryId(target.subgoal?.category_id || '');
      setStatus(target.subgoal?.status || 'active');
    } else if (target.kind === 'action') {
      setTitle(target.action?.title || '');
      setDescription(target.action?.description || '');
      setActionType(target.action?.action_type || 'one_time');
      setIsCompleted(Boolean(target.action?.is_completed));
    }
  }, [target]);

  if (!target) return null;

  const heading =
    target.kind === 'center'
      ? 'Edit Main Goal Center'
      : target.kind === 'subgoal'
        ? `Supporting Goal #${target.position}`
        : `Action #${target.position} · ${target.subgoal?.title || ''}`;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    const trimmed = title.trim();
    if (!trimmed) {
      setError('Title cannot be empty.');
      return;
    }

    setBusy(true);
    try {
      if (target.kind === 'center') {
        await onSaveCenter({
          center_label: trimmed,
          title: trimmed,
          description: description.trim(),
        });
      } else if (target.kind === 'subgoal') {
        await onSaveSubgoal(target.position, {
          title: trimmed,
          description: description.trim(),
          category_id: categoryId || null,
          status,
        });
      } else if (target.kind === 'action') {
        await onSaveAction(target.subgoal.id, target.position, {
          title: trimmed,
          description: description.trim(),
          action_type: actionType,
          is_completed: isCompleted,
        });
      }
      onClose();
    } catch (err) {
      setError(err.message || 'Unable to save cell.');
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async () => {
    setBusy(true);
    setError('');
    try {
      if (target.kind === 'subgoal' && target.subgoal?.id) {
        await onDeleteSubgoal(target.subgoal.id);
      } else if (target.kind === 'action' && target.action?.id) {
        await onDeleteAction(target.action.id);
      }
      onClose();
    } catch (err) {
      setError(err.message || 'Unable to remove entry.');
    } finally {
      setBusy(false);
    }
  };

  const handleCreateTask = async () => {
    if (!target.action?.id) return;
    setBusy(true);
    setError('');
    try {
      await onCreateTaskFromAction(target.action.id, {
        title: title.trim() || target.action.title,
        priority: taskPriority,
      });
      onClose();
    } catch (err) {
      setError(err.message || 'Unable to create task from action.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-label={heading}
    >
      <div className="lakshya-card max-h-[90vh] w-full max-w-md overflow-y-auto p-6">
        <div className="mb-4 flex items-start justify-between gap-3">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-brand-600 dark:text-brand-400">
              {target.kind === 'center'
                ? '9×9 Chart Center'
                : target.kind === 'subgoal'
                  ? 'Supporting Pillar'
                  : 'Action Step'}
            </p>
            <h3 className="mt-0.5 text-base font-semibold text-slate-900 dark:text-white">
              {heading}
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close editor"
            className="flex h-8 w-8 items-center justify-center rounded-lg text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {error && (
          <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-300">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="cellTitle" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
              Title <span className="text-rose-500">*</span>
            </label>
            <input
              id="cellTitle"
              className="lakshya-input"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              maxLength={160}
              placeholder={
                target.kind === 'subgoal'
                  ? 'e.g. Health & Energy'
                  : target.kind === 'action'
                    ? 'e.g. Walk 30 minutes daily'
                    : 'Your core ambition'
              }
              required
              autoFocus
            />
          </div>

          <div>
            <label htmlFor="cellDesc" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
              Notes / description
            </label>
            <textarea
              id="cellDesc"
              rows={2}
              className="lakshya-input resize-none"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              maxLength={1000}
            />
          </div>

          {target.kind === 'subgoal' && (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label htmlFor="sgCat" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
                  Category
                </label>
                <select
                  id="sgCat"
                  className="lakshya-input"
                  value={categoryId}
                  onChange={(e) => setCategoryId(e.target.value)}
                >
                  <option value="">None</option>
                  {categories.map((cat) => (
                    <option key={cat.id} value={cat.id}>
                      {cat.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label htmlFor="sgStatus" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
                  Status
                </label>
                <select
                  id="sgStatus"
                  className="lakshya-input"
                  value={status}
                  onChange={(e) => setStatus(e.target.value)}
                >
                  <option value="active">Active</option>
                  <option value="paused">Paused</option>
                  <option value="completed">Completed</option>
                </select>
              </div>
            </div>
          )}

          {target.kind === 'action' && (
            <div className="space-y-3">
              <div>
                <label htmlFor="actionType" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
                  Action type
                </label>
                <select
                  id="actionType"
                  className="lakshya-input"
                  value={actionType}
                  onChange={(e) => setActionType(e.target.value)}
                >
                  <option value="one_time">One-time action</option>
                  <option value="recurring">Recurring habit (full engine in Phase 4)</option>
                </select>
              </div>

              <label className="flex items-center gap-2.5 rounded-xl border border-slate-200 px-3 py-2.5 text-sm font-medium text-slate-700 dark:border-slate-700 dark:text-slate-200">
                <input
                  type="checkbox"
                  checked={isCompleted}
                  onChange={(e) => setIsCompleted(e.target.checked)}
                  className="h-4 w-4 rounded border-slate-300 text-emerald-600 focus:ring-emerald-500"
                />
                Mark action as completed
              </label>

              {target.action?.id && (
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-900/60">
                  <p className="mb-2 text-xs font-semibold text-slate-700 dark:text-slate-300">
                    Link to Tasks ({target.action.linked_task_count || 0} linked)
                  </p>
                  <div className="flex items-center gap-2">
                    <select
                      aria-label="Priority for linked task"
                      className="lakshya-input py-1.5 text-xs"
                      value={taskPriority}
                      onChange={(e) => setTaskPriority(e.target.value)}
                    >
                      <option value="high">High priority</option>
                      <option value="medium">Medium priority</option>
                      <option value="low">Low priority</option>
                    </select>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={handleCreateTask}
                      className="lakshya-btn-secondary shrink-0 py-1.5 text-xs"
                    >
                      <CheckSquare className="h-3.5 w-3.5" />
                      Add as Task
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}

          <div className="flex items-center justify-between gap-2 pt-2">
            {(target.kind === 'subgoal' && target.subgoal?.id) ||
            (target.kind === 'action' && target.action?.id) ? (
              <button
                type="button"
                disabled={busy}
                onClick={handleDelete}
                className="inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-xs font-semibold text-rose-600 hover:bg-rose-50 dark:text-rose-400 dark:hover:bg-rose-950/40"
              >
                <Trash2 className="h-3.5 w-3.5" />
                Remove
              </button>
            ) : (
              <span />
            )}

            <div className="flex items-center gap-2">
              <button type="button" onClick={onClose} className="lakshya-btn-secondary">
                Cancel
              </button>
              <button type="submit" className="lakshya-btn-primary" disabled={busy}>
                {busy ? 'Saving...' : 'Save'}
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}
