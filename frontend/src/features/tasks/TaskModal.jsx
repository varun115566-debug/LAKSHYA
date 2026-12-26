import { useEffect, useState } from 'react';
import { X } from 'lucide-react';
import {
  TASK_PRIORITIES,
  TASK_STATUSES,
  isoToLocalDateTimeInput,
  localDateTimeInputToIso,
} from './taskConstants';

export function TaskModal({ isOpen, onClose, onSave, task, categories, defaultView }) {
  const isEditing = Boolean(task?.id);

  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [priority, setPriority] = useState('medium');
  const [status, setStatus] = useState('pending');
  const [categoryId, setCategoryId] = useState('');
  const [dueLocal, setDueLocal] = useState('');
  const [estimatedMinutes, setEstimatedMinutes] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!isOpen) return;
    setError('');
    if (task) {
      setTitle(task.title || '');
      setDescription(task.description || '');
      setPriority(task.priority || 'medium');
      setStatus(task.status || 'pending');
      setCategoryId(task.category_id || '');
      setDueLocal(isoToLocalDateTimeInput(task.due_at));
      setEstimatedMinutes(task.estimated_minutes != null ? String(task.estimated_minutes) : '');
    } else {
      setTitle('');
      setDescription('');
      setPriority('medium');
      setStatus('pending');
      setCategoryId('');
      // Default to today 18:00 when adding from Today view
      if (defaultView === 'today') {
        const d = new Date();
        d.setHours(18, 0, 0, 0);
        setDueLocal(isoToLocalDateTimeInput(d.toISOString()));
      } else {
        setDueLocal('');
      }
      setEstimatedMinutes('');
    }
  }, [isOpen, task, defaultView]);

  if (!isOpen) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    const trimmedTitle = title.trim();
    if (!trimmedTitle) {
      setError('Please enter a task title.');
      return;
    }

    const parsedMinutes =
      estimatedMinutes.trim() === '' ? null : Number.parseInt(estimatedMinutes, 10);
    if (parsedMinutes !== null && (Number.isNaN(parsedMinutes) || parsedMinutes < 0 || parsedMinutes > 1440)) {
      setError('Estimated minutes must be between 0 and 1440.');
      return;
    }

    setSubmitting(true);
    try {
      await onSave({
        title: trimmedTitle,
        description: description.trim(),
        priority,
        status,
        category_id: categoryId || null,
        due_at: dueLocal ? localDateTimeInputToIso(dueLocal) : null,
        estimated_minutes: parsedMinutes,
      });
      onClose();
    } catch (err) {
      setError(err.message || 'Unable to save task.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-label={isEditing ? 'Edit task' : 'Create task'}
    >
      <div className="lakshya-card max-h-[90vh] w-full max-w-lg overflow-y-auto p-6">
        <div className="mb-5 flex items-center justify-between">
          <div>
            <h3 className="text-lg font-semibold text-slate-900 dark:text-white">
              {isEditing ? 'Edit task' : 'New task'}
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Tasks persist securely in your private Supabase workspace.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="flex h-8 w-8 items-center justify-center rounded-lg text-slate-400 transition hover:bg-slate-100 hover:text-slate-600 dark:hover:bg-slate-800 dark:hover:text-slate-200"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {error && (
          <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-300">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="taskTitle" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
              Title <span className="text-rose-500">*</span>
            </label>
            <input
              id="taskTitle"
              className="lakshya-input"
              placeholder="e.g. Complete quarterly roadmap draft"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              maxLength={200}
              required
              autoFocus
            />
          </div>

          <div>
            <label htmlFor="taskDesc" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
              Description
            </label>
            <textarea
              id="taskDesc"
              rows={3}
              className="lakshya-input resize-none"
              placeholder="Optional context, checklist notes, or links..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              maxLength={2000}
            />
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="taskPriority" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
                Priority
              </label>
              <select
                id="taskPriority"
                className="lakshya-input"
                value={priority}
                onChange={(e) => setPriority(e.target.value)}
              >
                {TASK_PRIORITIES.map((p) => (
                  <option key={p.value} value={p.value}>
                    {p.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="taskStatus" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
                Status
              </label>
              <select
                id="taskStatus"
                className="lakshya-input"
                value={status}
                onChange={(e) => setStatus(e.target.value)}
              >
                {TASK_STATUSES.map((s) => (
                  <option key={s.value} value={s.value}>
                    {s.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="taskCategory" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
                Category
              </label>
              <select
                id="taskCategory"
                className="lakshya-input"
                value={categoryId}
                onChange={(e) => setCategoryId(e.target.value)}
              >
                <option value="">No category</option>
                {categories.map((cat) => (
                  <option key={cat.id} value={cat.id}>
                    {cat.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="taskMinutes" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
                Estimated minutes
              </label>
              <input
                id="taskMinutes"
                type="number"
                min={0}
                max={1440}
                className="lakshya-input"
                placeholder="e.g. 30"
                value={estimatedMinutes}
                onChange={(e) => setEstimatedMinutes(e.target.value)}
              />
            </div>
          </div>

          <div>
            <div className="mb-1.5 flex items-center justify-between">
              <label htmlFor="taskDue" className="text-sm font-medium text-slate-700 dark:text-slate-300">
                Deadline
              </label>
              {dueLocal && (
                <button
                  type="button"
                  onClick={() => setDueLocal('')}
                  className="text-xs font-medium text-slate-500 hover:text-slate-700 dark:text-slate-400"
                >
                  Clear deadline
                </button>
              )}
            </div>
            <input
              id="taskDue"
              type="datetime-local"
              className="lakshya-input"
              value={dueLocal}
              onChange={(e) => setDueLocal(e.target.value)}
            />
          </div>

          <div className="flex items-center justify-end gap-2.5 pt-2">
            <button type="button" onClick={onClose} className="lakshya-btn-secondary">
              Cancel
            </button>
            <button type="submit" className="lakshya-btn-primary" disabled={submitting}>
              {submitting ? 'Saving...' : isEditing ? 'Save changes' : 'Create task'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
