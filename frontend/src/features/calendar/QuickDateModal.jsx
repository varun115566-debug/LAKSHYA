import { useEffect, useState } from 'react';
import { CheckSquare, FileText, Lightbulb, X } from 'lucide-react';
import { api } from '../../services/apiClient';

export function QuickDateModal({
  dateIso,
  accessToken,
  categories,
  goals,
  onClose,
  onCreated,
}) {
  const [mode, setMode] = useState('task'); // task | note

  // Task fields
  const [taskTitle, setTaskTitle] = useState('');
  const [taskDesc, setTaskDesc] = useState('');
  const [taskTime, setTaskTime] = useState('18:00');
  const [taskPriority, setTaskPriority] = useState('medium');
  const [taskCategoryId, setTaskCategoryId] = useState('');
  const [taskMinutes, setTaskMinutes] = useState('');

  // Note fields
  const [noteType, setNoteType] = useState('note');
  const [noteTitle, setNoteTitle] = useState('');
  const [noteContent, setNoteContent] = useState('');
  const [noteCategoryId, setNoteCategoryId] = useState('');
  const [noteGoalId, setNoteGoalId] = useState('');

  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!dateIso) return;
    setError('');
    setMode('task');
    setTaskTitle('');
    setTaskDesc('');
    setTaskTime('18:00');
    setTaskPriority('medium');
    setTaskCategoryId('');
    setTaskMinutes('');
    setNoteType('note');
    setNoteTitle('');
    setNoteContent('');
    setNoteCategoryId('');
    setNoteGoalId('');
  }, [dateIso]);

  if (!dateIso) return null;

  const formattedDate = (() => {
    const [y, m, d] = dateIso.split('-').map(Number);
    const dt = new Date(y, (m || 1) - 1, d || 1);
    return dt.toLocaleDateString('en-US', {
      weekday: 'long',
      month: 'long',
      day: 'numeric',
      year: 'numeric',
    });
  })();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSaving(true);
    try {
      if (mode === 'task') {
        const title = taskTitle.trim();
        if (!title) {
          setError('Please enter a task title.');
          setSaving(false);
          return;
        }
        const [y, m, d] = dateIso.split('-').map(Number);
        const [hh, mm] = (taskTime || '18:00').split(':').map(Number);
        const localDue = new Date(y, (m || 1) - 1, d || 1, hh || 0, mm || 0, 0, 0);
        const mins =
          taskMinutes.trim() === '' ? null : Number.parseInt(taskMinutes, 10);

        await api.createTask(accessToken, {
          title,
          description: taskDesc.trim(),
          priority: taskPriority,
          category_id: taskCategoryId || null,
          due_at: localDue.toISOString(),
          estimated_minutes: mins !== null && !Number.isNaN(mins) ? mins : null,
        });
        onCreated(`Task "${title}" added for ${dateIso}.`);
      } else {
        const title = noteTitle.trim();
        if (!title) {
          setError('Please enter a note title.');
          setSaving(false);
          return;
        }
        const body = noteContent.trim();
        await api.createNote(accessToken, {
          note_type: noteType,
          title,
          content: body ? `[${dateIso}] ${body}` : `[${dateIso}]`,
          category_id: noteCategoryId || null,
          goal_id: noteGoalId || null,
        });
        onCreated(`${noteType === 'idea' ? 'Idea' : 'Note'} "${title}" saved for ${dateIso}.`);
      }
      onClose();
    } catch (err) {
      setError(err.message || 'Unable to save entry.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center bg-slate-950/50 p-0 backdrop-blur-sm sm:items-center sm:p-4"
      role="dialog"
      aria-modal="true"
      aria-label={`Add entry for ${formattedDate}`}
      onClick={onClose}
    >
      <div
        className="lakshya-card max-h-[90vh] w-full overflow-y-auto rounded-b-none rounded-t-3xl p-5 pb-[calc(1.25rem+env(safe-area-inset-bottom))] sm:max-w-md sm:rounded-2xl sm:p-6"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-4 flex items-start justify-between gap-2">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-brand-600 dark:text-brand-400">
              Quick Add
            </p>
            <h3 className="text-base font-semibold text-slate-900 dark:text-white">
              {formattedDate}
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="flex h-8 w-8 items-center justify-center rounded-lg text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Mode Switcher */}
        <div className="mb-4 grid grid-cols-2 gap-2 rounded-xl bg-slate-100 p-1 dark:bg-slate-800">
          <button
            type="button"
            onClick={() => setMode('task')}
            className={`inline-flex items-center justify-center gap-1.5 rounded-lg py-2 text-xs font-semibold transition ${
              mode === 'task'
                ? 'bg-white text-brand-700 shadow-sm dark:bg-slate-900 dark:text-brand-300'
                : 'text-slate-600 dark:text-slate-400'
            }`}
          >
            <CheckSquare className="h-3.5 w-3.5" />
            Task
          </button>
          <button
            type="button"
            onClick={() => setMode('note')}
            className={`inline-flex items-center justify-center gap-1.5 rounded-lg py-2 text-xs font-semibold transition ${
              mode === 'note'
                ? 'bg-white text-brand-700 shadow-sm dark:bg-slate-900 dark:text-brand-300'
                : 'text-slate-600 dark:text-slate-400'
            }`}
          >
            <FileText className="h-3.5 w-3.5" />
            Note / Idea
          </button>
        </div>

        {error && (
          <div className="mb-3 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-300">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-3.5">
          {mode === 'task' ? (
            <>
              <input
                className="lakshya-input"
                placeholder="Task title..."
                value={taskTitle}
                onChange={(e) => setTaskTitle(e.target.value)}
                maxLength={200}
                required
                autoFocus
              />
              <textarea
                rows={2}
                className="lakshya-input resize-none"
                placeholder="Description (optional)..."
                value={taskDesc}
                onChange={(e) => setTaskDesc(e.target.value)}
              />
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-600 dark:text-slate-400">
                    Time
                  </label>
                  <input
                    type="time"
                    className="lakshya-input"
                    value={taskTime}
                    onChange={(e) => setTaskTime(e.target.value)}
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-600 dark:text-slate-400">
                    Priority
                  </label>
                  <select
                    className="lakshya-input"
                    value={taskPriority}
                    onChange={(e) => setTaskPriority(e.target.value)}
                  >
                    <option value="high">High</option>
                    <option value="medium">Medium</option>
                    <option value="low">Low</option>
                  </select>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <select
                  aria-label="Task category"
                  className="lakshya-input"
                  value={taskCategoryId}
                  onChange={(e) => setTaskCategoryId(e.target.value)}
                >
                  <option value="">No category</option>
                  {categories.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
                <input
                  type="number"
                  min={0}
                  max={1440}
                  className="lakshya-input"
                  placeholder="Minutes (opt.)"
                  value={taskMinutes}
                  onChange={(e) => setTaskMinutes(e.target.value)}
                />
              </div>
            </>
          ) : (
            <>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setNoteType('note')}
                  className={`inline-flex items-center gap-1 rounded-lg px-3 py-1.5 text-xs font-semibold ${
                    noteType === 'note'
                      ? 'bg-brand-600 text-white'
                      : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'
                  }`}
                >
                  <FileText className="h-3.5 w-3.5" /> Note
                </button>
                <button
                  type="button"
                  onClick={() => setNoteType('idea')}
                  className={`inline-flex items-center gap-1 rounded-lg px-3 py-1.5 text-xs font-semibold ${
                    noteType === 'idea'
                      ? 'bg-amber-500 text-white'
                      : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'
                  }`}
                >
                  <Lightbulb className="h-3.5 w-3.5" /> Idea
                </button>
              </div>
              <input
                className="lakshya-input"
                placeholder={noteType === 'idea' ? 'Idea title...' : 'Note title...'}
                value={noteTitle}
                onChange={(e) => setNoteTitle(e.target.value)}
                maxLength={200}
                required
                autoFocus
              />
              <textarea
                rows={3}
                className="lakshya-input resize-none"
                placeholder="Write your note or idea..."
                value={noteContent}
                onChange={(e) => setNoteContent(e.target.value)}
              />
              <div className="grid grid-cols-2 gap-3">
                <select
                  aria-label="Note category"
                  className="lakshya-input"
                  value={noteCategoryId}
                  onChange={(e) => setNoteCategoryId(e.target.value)}
                >
                  <option value="">No category</option>
                  {categories.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
                <select
                  aria-label="Link to goal"
                  className="lakshya-input"
                  value={noteGoalId}
                  onChange={(e) => setNoteGoalId(e.target.value)}
                >
                  <option value="">No linked goal</option>
                  {goals.map((g) => (
                    <option key={g.id} value={g.id}>
                      {g.title}
                    </option>
                  ))}
                </select>
              </div>
            </>
          )}

          <div className="flex items-center justify-end gap-2 pt-2">
            <button type="button" onClick={onClose} className="lakshya-btn-secondary">
              Cancel
            </button>
            <button type="submit" disabled={saving} className="lakshya-btn-primary">
              {saving ? 'Saving...' : mode === 'task' ? 'Add Task' : `Save ${noteType}`}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
