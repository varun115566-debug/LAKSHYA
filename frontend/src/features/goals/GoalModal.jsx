import { useEffect, useState } from 'react';
import { X } from 'lucide-react';

const PRIORITIES = [
  { value: 'high', label: 'High' },
  { value: 'medium', label: 'Medium' },
  { value: 'low', label: 'Low' },
];

const STATUSES = [
  { value: 'active', label: 'Active' },
  { value: 'paused', label: 'Paused' },
  { value: 'completed', label: 'Completed' },
  { value: 'archived', label: 'Archived' },
];

export function GoalModal({ isOpen, onClose, onSave, goal, categories }) {
  const isEditing = Boolean(goal?.id);

  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [categoryId, setCategoryId] = useState('');
  const [priority, setPriority] = useState('medium');
  const [status, setStatus] = useState('active');
  const [startDate, setStartDate] = useState('');
  const [targetDate, setTargetDate] = useState('');
  const [notes, setNotes] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!isOpen) return;
    setError('');
    if (goal) {
      setTitle(goal.title || '');
      setDescription(goal.description || '');
      setCategoryId(goal.category_id || '');
      setPriority(goal.priority || 'medium');
      setStatus(goal.status || 'active');
      setStartDate(goal.start_date || '');
      setTargetDate(goal.target_date || '');
      setNotes(goal.notes || '');
    } else {
      setTitle('');
      setDescription('');
      setCategoryId('');
      setPriority('medium');
      setStatus('active');
      setStartDate(new Date().toISOString().slice(0, 10));
      setTargetDate('');
      setNotes('');
    }
  }, [isOpen, goal]);

  if (!isOpen) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    const trimmed = title.trim();
    if (!trimmed) {
      setError('Goal title is required.');
      return;
    }
    if (startDate && targetDate && targetDate < startDate) {
      setError('Target completion date must be on or after the start date.');
      return;
    }

    setSubmitting(true);
    try {
      await onSave({
        title: trimmed,
        description: description.trim(),
        category_id: categoryId || null,
        priority,
        status,
        start_date: startDate || null,
        target_date: targetDate || null,
        notes: notes.trim(),
      });
      onClose();
    } catch (err) {
      setError(err.message || 'Unable to save goal.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-label={isEditing ? 'Edit goal' : 'Create goal'}
    >
      <div className="lakshya-card max-h-[90vh] w-full max-w-lg overflow-y-auto p-6">
        <div className="mb-5 flex items-center justify-between">
          <div>
            <h3 className="text-lg font-semibold text-slate-900 dark:text-white">
              {isEditing ? 'Edit goal' : 'New goal'}
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Every goal automatically gets its own 9×9 Mandala chart.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="flex h-8 w-8 items-center justify-center rounded-lg text-slate-400 hover:bg-slate-100 hover:text-slate-600 dark:hover:bg-slate-800"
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
            <label htmlFor="goalTitle" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
              Goal title <span className="text-rose-500">*</span>
            </label>
            <input
              id="goalTitle"
              className="lakshya-input"
              placeholder="e.g. Launch my SaaS product"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              maxLength={160}
              required
              autoFocus
            />
          </div>

          <div>
            <label htmlFor="goalDesc" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
              Description
            </label>
            <textarea
              id="goalDesc"
              rows={2}
              className="lakshya-input resize-none"
              placeholder="Why does this goal matter?"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              maxLength={2000}
            />
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div>
              <label htmlFor="goalCategory" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
                Category
              </label>
              <select
                id="goalCategory"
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
              <label htmlFor="goalPriority" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
                Priority
              </label>
              <select
                id="goalPriority"
                className="lakshya-input"
                value={priority}
                onChange={(e) => setPriority(e.target.value)}
              >
                {PRIORITIES.map((p) => (
                  <option key={p.value} value={p.value}>
                    {p.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="goalStatus" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
                Status
              </label>
              <select
                id="goalStatus"
                className="lakshya-input"
                value={status}
                onChange={(e) => setStatus(e.target.value)}
              >
                {STATUSES.map((s) => (
                  <option key={s.value} value={s.value}>
                    {s.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="goalStart" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
                Start date
              </label>
              <input
                id="goalStart"
                type="date"
                className="lakshya-input"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
              />
            </div>

            <div>
              <label htmlFor="goalTarget" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
                Target completion date
              </label>
              <input
                id="goalTarget"
                type="date"
                className="lakshya-input"
                value={targetDate}
                onChange={(e) => setTargetDate(e.target.value)}
              />
            </div>
          </div>

          <div>
            <label htmlFor="goalNotes" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
              Notes
            </label>
            <textarea
              id="goalNotes"
              rows={2}
              className="lakshya-input resize-none"
              placeholder="Milestones, success criteria, or reflections..."
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              maxLength={4000}
            />
          </div>

          <div className="flex items-center justify-end gap-2.5 pt-2">
            <button type="button" onClick={onClose} className="lakshya-btn-secondary">
              Cancel
            </button>
            <button type="submit" className="lakshya-btn-primary" disabled={submitting}>
              {submitting ? 'Saving...' : isEditing ? 'Save changes' : 'Create goal'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
