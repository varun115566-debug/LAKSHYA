import { useCallback, useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  Grid3X3,
  Maximize2,
  Minimize2,
} from 'lucide-react';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { useAuth } from '../context/AuthContext';
import { CellEditorModal } from '../features/life-chart/CellEditorModal';
import { MandalaChart } from '../features/life-chart/MandalaChart';
import { api } from '../services/apiClient';

export function LifeChartPage() {
  const { accessToken } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const goalId = searchParams.get('goalId') || '';

  const [chart, setChart] = useState(null);
  const [goals, setGoals] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [toast, setToast] = useState('');

  // On smaller viewports default to focused 3×3 zoom so every cell is easy to tap
  const [zoomMode, setZoomMode] = useState(() =>
    typeof window !== 'undefined' ? window.innerWidth < 1024 : false,
  );
  const [focusedBlock, setFocusedBlock] = useState('center');
  const [editorTarget, setEditorTarget] = useState(null);

  const showToast = (message) => {
    setToast(message);
    setTimeout(() => setToast(''), 3500);
  };

  const loadChart = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError('');
    try {
      const [chartRes, goalsRes, catsRes] = await Promise.all([
        goalId ? api.getGoalChart(accessToken, goalId) : api.getMasterChart(accessToken),
        api.listGoals(accessToken),
        api.listCategories(accessToken),
      ]);
      setChart(chartRes);
      setGoals(goalsRes.goals || []);
      setCategories(catsRes || []);
    } catch (err) {
      setError(err.message || 'Failed to load 9×9 Life Chart.');
    } finally {
      setLoading(false);
    }
  }, [accessToken, goalId]);

  useEffect(() => {
    loadChart();
    setFocusedBlock('center');
  }, [loadChart]);

  const handleSwitchChart = (nextGoalId) => {
    if (nextGoalId) {
      setSearchParams({ goalId: nextGoalId });
    } else {
      setSearchParams({});
    }
  };

  const handleSaveCenter = async (payload) => {
    const updated = await api.updateChartCenter(accessToken, chart.id, payload);
    setChart(updated);
    showToast('Main goal center updated.');
  };

  const handleSaveSubgoal = async (position, payload) => {
    const updated = await api.upsertSubgoal(accessToken, chart.id, position, payload);
    setChart(updated);
    showToast(`Supporting goal #${position} saved.`);
  };

  const handleDeleteSubgoal = async (subgoalId) => {
    const updated = await api.deleteSubgoal(accessToken, subgoalId);
    setChart(updated);
    setFocusedBlock('center');
    showToast('Supporting goal removed.');
  };

  const handleSaveAction = async (subgoalId, position, payload) => {
    const updated = await api.upsertAction(accessToken, subgoalId, position, payload);
    setChart(updated);
    showToast(`Action #${position} saved — progress updated.`);
  };

  const handleDeleteAction = async (actionId) => {
    const updated = await api.deleteAction(accessToken, actionId);
    setChart(updated);
    showToast('Action removed — progress recalculated.');
  };

  const handleCreateTaskFromAction = async (actionId, payload) => {
    await api.createTaskFromAction(accessToken, actionId, payload);
    await loadChart();
    showToast('Task created and linked to this action!');
  };

  return (
    <div className="w-full min-w-0 space-y-4 sm:space-y-5">
      {/* Header & Switcher */}
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <Grid3X3 className="h-5 w-5 shrink-0 text-brand-600 dark:text-brand-400" />
            <h2 className="truncate text-lg font-bold tracking-tight text-slate-900 dark:text-white sm:text-xl">
              {chart?.chart_type === 'individual' ? chart.title : 'Master Life Chart'}
            </h2>
          </div>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400 sm:text-sm">
            81 visual cells · {chart?.unique_entries_count || 1} / 73 unique entries filled (1 main
            goal · 8 supporting goals · 64 actions).
          </p>
        </div>

        <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap sm:items-center">
          <select
            aria-label="Select chart"
            className="lakshya-input w-full py-2 text-sm sm:w-auto sm:min-w-[210px]"
            value={goalId}
            onChange={(e) => handleSwitchChart(e.target.value)}
          >
            <option value="">Master Life Chart</option>
            {goals.map((g) => (
              <option key={g.id} value={g.id}>
                Goal: {g.title}
              </option>
            ))}
          </select>

          <div className="grid grid-cols-2 gap-2 sm:flex">
            <button
              type="button"
              onClick={() => setZoomMode((prev) => !prev)}
              className="lakshya-btn-secondary py-2 text-xs"
            >
              {zoomMode ? (
                <>
                  <Maximize2 className="h-3.5 w-3.5" /> Full 9×9
                </>
              ) : (
                <>
                  <Minimize2 className="h-3.5 w-3.5" /> Zoom 3×3
                </>
              )}
            </button>

            <Link to="/goals" className="lakshya-btn-secondary py-2 text-xs">
              <ArrowLeft className="h-3.5 w-3.5" />
              Goals
            </Link>
          </div>
        </div>
      </div>

      {/* Progress Strip */}
      {chart && (
        <div className="lakshya-card flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-4">
            <div>
              <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                Chart Progress
              </p>
              <p className="text-xl font-bold text-slate-900 dark:text-white">
                {Number(chart.progress_pct || 0)}%
              </p>
            </div>
            <div className="h-8 w-px bg-slate-200 dark:bg-slate-800" />
            <div>
              <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                Supporting Goals
              </p>
              <p className="text-xl font-bold text-slate-900 dark:text-white">
                {(chart.subgoals || []).length} / 8
              </p>
            </div>
          </div>

          <div className="w-full sm:max-w-xs">
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
              <div
                className="h-full rounded-full bg-brand-600 transition-all duration-300"
                style={{ width: `${Math.min(100, Math.max(0, Number(chart.progress_pct || 0)))}%` }}
              />
            </div>
            <p className="mt-1 text-right text-[11px] text-slate-500 dark:text-slate-400">
              Click any cell to edit or turn actions into tasks
            </p>
          </div>
        </div>
      )}

      {/* Pillar Quick-Jump Tabs when in Zoom 3×3 Focus mode */}
      {zoomMode && chart && (
        <div className="flex gap-1.5 overflow-x-auto pb-1">
          <button
            type="button"
            onClick={() => setFocusedBlock('center')}
            className={`shrink-0 rounded-xl border px-3 py-1.5 text-xs font-semibold transition ${
              focusedBlock === 'center'
                ? 'border-brand-600 bg-brand-600 text-white'
                : 'border-slate-200 bg-white text-slate-600 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300'
            }`}
          >
            Center Overview
          </button>
          {[1, 2, 3, 4, 5, 6, 7, 8].map((pos) => {
            const sg = (chart.subgoals || []).find((s) => s.position === pos);
            return (
              <button
                key={pos}
                type="button"
                onClick={() => setFocusedBlock(pos)}
                className={`shrink-0 rounded-xl border px-3 py-1.5 text-xs font-semibold transition ${
                  focusedBlock === pos
                    ? 'border-brand-600 bg-brand-600 text-white'
                    : 'border-slate-200 bg-white text-slate-600 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300'
                }`}
              >
                {sg ? sg.title : `Pillar ${pos}`}
              </button>
            );
          })}
        </div>
      )}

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
        <LoadingSpinner label="Loading 9×9 Mandala chart..." />
      ) : (
        <MandalaChart
          chart={chart}
          focusedBlock={zoomMode ? focusedBlock : null}
          onFocusBlock={(pos) => {
            setZoomMode(true);
            setFocusedBlock(pos);
          }}
          compact={zoomMode}
          onSelectCenter={(c) => setEditorTarget({ kind: 'center', chart: c })}
          onSelectSubgoal={(position, subgoal) =>
            setEditorTarget({ kind: 'subgoal', position, subgoal })
          }
          onSelectAction={(subgoal, position, action) =>
            setEditorTarget({ kind: 'action', subgoal, position, action })
          }
        />
      )}

      <CellEditorModal
        target={editorTarget}
        categories={categories}
        onClose={() => setEditorTarget(null)}
        onSaveCenter={handleSaveCenter}
        onSaveSubgoal={handleSaveSubgoal}
        onDeleteSubgoal={handleDeleteSubgoal}
        onSaveAction={handleSaveAction}
        onDeleteAction={handleDeleteAction}
        onCreateTaskFromAction={handleCreateTaskFromAction}
      />
    </div>
  );
}
