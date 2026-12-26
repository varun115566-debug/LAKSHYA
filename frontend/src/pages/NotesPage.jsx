import { useCallback, useEffect, useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  CheckSquare,
  FileText,
  Lightbulb,
  Plus,
  Target,
  Trash2,
} from 'lucide-react';
import { EmptyState } from '../components/common/EmptyState';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/apiClient';

export function NotesPage() {
  const { accessToken } = useAuth();
  const [notes, setNotes] = useState([]);
  const [counts, setCounts] = useState({ notes_count: 0, ideas_count: 0 });
  const [categories, setCategories] = useState([]);
  const [goals, setGoals] = useState([]);
  const [typeFilter, setTypeFilter] = useState('');

  const [noteType, setNoteType] = useState('note');
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [categoryId, setCategoryId] = useState('');
  const [goalId, setGoalId] = useState('');

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [toast, setToast] = useState('');
  const [saving, setSaving] = useState(false);

  const showToast = (msg) => {
    setToast(msg);
    setTimeout(() => setToast(''), 3500);
  };

  const loadData = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError('');
    try {
      const [notesRes, catsRes, goalsRes] = await Promise.all([
        api.listNotes(accessToken, { type: typeFilter }),
        api.listCategories(accessToken),
        api.listGoals(accessToken),
      ]);
      setNotes(notesRes.notes || []);
      setCounts({
        notes_count: notesRes.notes_count || 0,
        ideas_count: notesRes.ideas_count || 0,
      });
      setCategories(catsRes || []);
      setGoals(goalsRes.goals || []);
    } catch (err) {
      setError(err.message || 'Failed to load notes.');
    } finally {
      setLoading(false);
    }
  }, [accessToken, typeFilter]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!title.trim()) return;
    setSaving(true);
    setError('');
    try {
      await api.createNote(accessToken, {
        note_type: noteType,
        title: title.trim(),
        content: content.trim(),
        category_id: categoryId || null,
        goal_id: goalId || null,
      });
      setTitle('');
      setContent('');
      setCategoryId('');
      setGoalId('');
      await loadData();
      showToast(noteType === 'idea' ? 'Idea saved.' : 'Note saved.');
    } catch (err) {
      setError(err.message || 'Failed to save.');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.deleteNote(accessToken, id);
      await loadData();
    } catch (err) {
      setError(err.message || 'Failed to delete.');
    }
  };

  const handleConvertTask = async (note) => {
    try {
      await api.convertNoteToTask(accessToken, note.id);
      await loadData();
      showToast(`Converted "${note.title}" into a task!`);
    } catch (err) {
      setError(err.message || 'Failed to convert to task.');
    }
  };

  const handleConvertGoal = async (note) => {
    try {
      await api.convertNoteToGoal(accessToken, note.id);
      await loadData();
      showToast(`Converted "${note.title}" into a goal with its own 9×9 chart!`);
    } catch (err) {
      setError(err.message || 'Failed to convert to goal.');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold tracking-tight text-slate-900 dark:text-white">
          Notes &amp; Ideas
        </h2>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Capture thoughts by category, link them to goals, and convert them into tasks or goals.
        </p>
      </div>

      {/* Capture Form */}
      <form onSubmit={handleCreate} className="lakshya-card space-y-3 p-5">
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setNoteType('note')}
            className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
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
            className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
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
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          maxLength={200}
          required
        />

        <textarea
          rows={3}
          className="lakshya-input resize-none"
          placeholder="Write down details, context, or next steps..."
          value={content}
          onChange={(e) => setContent(e.target.value)}
        />

        <div className="flex flex-col gap-2.5 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-col gap-2 sm:flex-row">
            <select
              className="lakshya-input sm:w-44"
              value={categoryId}
              onChange={(e) => setCategoryId(e.target.value)}
            >
              <option value="">No category</option>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>

            <select
              className="lakshya-input sm:w-48"
              value={goalId}
              onChange={(e) => setGoalId(e.target.value)}
            >
              <option value="">No linked goal</option>
              {goals.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.title}
                </option>
              ))}
            </select>
          </div>

          <button type="submit" disabled={saving} className="lakshya-btn-primary">
            <Plus className="h-4 w-4" />
            {saving ? 'Saving...' : `Save ${noteType}`}
          </button>
        </div>
      </form>

      {/* Filter Tabs */}
      <div className="flex gap-2">
        {[
          { id: '', label: `All (${counts.notes_count + counts.ideas_count})` },
          { id: 'note', label: `Notes (${counts.notes_count})` },
          { id: 'idea', label: `Ideas (${counts.ideas_count})` },
        ].map((tab) => (
          <button
            key={tab.id || 'all'}
            type="button"
            onClick={() => setTypeFilter(tab.id)}
            className={`rounded-xl border px-3.5 py-1.5 text-xs font-semibold transition ${
              typeFilter === tab.id
                ? 'border-brand-600 bg-brand-600 text-white'
                : 'border-slate-200 bg-white text-slate-600 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {toast && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm font-medium text-emerald-800 dark:border-emerald-900/60 dark:bg-emerald-950/40 dark:text-emerald-300">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{toast}</span>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <LoadingSpinner label="Loading notes..." />
      ) : notes.length === 0 ? (
        <EmptyState
          icon={FileText}
          title="No notes or ideas yet"
          description="Save an idea above, then turn it directly into a task or a full 9×9 goal chart whenever you are ready."
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {notes.map((n) => (
            <div key={n.id} className="lakshya-card flex flex-col justify-between p-5">
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span
                    className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold capitalize ${
                      n.note_type === 'idea'
                        ? 'bg-amber-50 text-amber-700 dark:bg-amber-950/50 dark:text-amber-300'
                        : 'bg-brand-50 text-brand-700 dark:bg-brand-950/50 dark:text-brand-300'
                    }`}
                  >
                    {n.note_type === 'idea' ? (
                      <Lightbulb className="h-3 w-3" />
                    ) : (
                      <FileText className="h-3 w-3" />
                    )}
                    {n.note_type}
                  </span>

                  <button
                    type="button"
                    onClick={() => handleDelete(n.id)}
                    aria-label={`Delete ${n.title}`}
                    className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-950/40"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>

                <h3 className="mt-2.5 text-base font-semibold text-slate-900 dark:text-white">
                  {n.title}
                </h3>
                {n.content && (
                  <p className="mt-1.5 whitespace-pre-wrap text-sm text-slate-500 dark:text-slate-400">
                    {n.content}
                  </p>
                )}
              </div>

              <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3 dark:border-slate-800">
                <button
                  type="button"
                  onClick={() => handleConvertTask(n)}
                  className="lakshya-btn-secondary py-1.5 text-xs"
                >
                  <CheckSquare className="h-3.5 w-3.5" />
                  {n.converted_task_id ? 'Task created (+ another)' : 'Convert to Task'}
                </button>
                <button
                  type="button"
                  onClick={() => handleConvertGoal(n)}
                  className="lakshya-btn-secondary py-1.5 text-xs"
                >
                  <Target className="h-3.5 w-3.5" />
                  {n.converted_goal_id ? 'Goal created (+ another)' : 'Convert to Goal'}
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
