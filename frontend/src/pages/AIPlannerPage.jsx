import { useCallback, useEffect, useState } from 'react';
import {
  AlertCircle,
  ArrowDown,
  ArrowUp,
  CheckCircle2,
  HeartHandshake,
  MessageSquare,
  ShieldCheck,
  Sparkles,
  Trash2,
  Wand2,
} from 'lucide-react';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/apiClient';

const REASON_OPTIONS = [
  { value: 'too_busy', label: 'Too busy' },
  { value: 'forgot', label: 'Forgot' },
  { value: 'too_difficult', label: 'Task was too difficult' },
  { value: 'not_enough_time', label: 'Not enough time' },
  { value: 'lost_motivation', label: 'Lost motivation' },
  { value: 'unexpected_situation', label: 'Unexpected situation' },
  { value: 'other', label: 'Other reason' },
];

export function AIPlannerPage() {
  const { accessToken } = useAuth();
  const [tab, setTab] = useState('planner');
  const [aiStatus, setAiStatus] = useState({ openai_configured: true, model: 'gpt-4o-mini' });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [toast, setToast] = useState('');

  // Shared context lists
  const [tasks, setTasks] = useState([]);
  const [goals, setGoals] = useState([]);

  // Daily planner state
  const [focusHours, setFocusHours] = useState(4);
  const [focusMinutes, setFocusMinutes] = useState(0);
  const totalAvailableMinutes = (Number(focusHours) || 0) * 60 + (Number(focusMinutes) || 0);
  const [plan, setPlan] = useState(null);
  const [draftItems, setDraftItems] = useState([]);
  const [generatingPlan, setGeneratingPlan] = useState(false);
  const [savingPlan, setSavingPlan] = useState(false);

  // NL task state
  const [nlText, setNlText] = useState('');
  const [parsedTask, setParsedTask] = useState(null);
  const [parsing, setParsing] = useState(false);

  // Accountability state
  const [accTaskId, setAccTaskId] = useState('');
  const [reasonCode, setReasonCode] = useState('too_busy');
  const [reasonDetails, setReasonDetails] = useState('');
  const [accHistory, setAccHistory] = useState([]);
  const [submittingAcc, setSubmittingAcc] = useState(false);

  // Coach / breakdown state
  const [chatMessage, setChatMessage] = useState('');
  const [chatReply, setChatReply] = useState(null);
  const [askingCoach, setAskingCoach] = useState(false);
  const [breakdownGoalId, setBreakdownGoalId] = useState('');
  const [breakdownResult, setBreakdownResult] = useState(null);
  const [breakingDown, setBreakingDown] = useState(false);

  const showToast = (msg) => {
    setToast(msg);
    setTimeout(() => setToast(''), 4000);
  };

  const loadInitial = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError('');
    try {
      const [statusRes, planRes, tasksRes, goalsRes, accRes] = await Promise.all([
        api.getAIStatus(accessToken),
        api.getDailyPlan(accessToken),
        api.listTasks(accessToken, { view: 'all' }),
        api.listGoals(accessToken),
        api.listAccountability(accessToken),
      ]);
      setAiStatus(statusRes);
      setPlan(planRes);
      setDraftItems(planRes?.items || []);
      if (planRes?.available_minutes) {
        setFocusHours(Math.floor(planRes.available_minutes / 60));
        setFocusMinutes(planRes.available_minutes % 60);
      }
      setTasks(tasksRes.tasks || []);
      setGoals(goalsRes.goals || []);
      setAccHistory(accRes || []);
    } catch (err) {
      setError(err.message || 'Failed to load AI Planner.');
    } finally {
      setLoading(false);
    }
  }, [accessToken]);

  useEffect(() => {
    loadInitial();
  }, [loadInitial]);

  // --- Daily Planner actions ---
  const handleGeneratePlan = async () => {
    if (totalAvailableMinutes < 30 || totalAvailableMinutes > 960) {
      setError('Available focus time must be between 30 minutes (0h 30m) and 16 hours (16h 0m).');
      return;
    }
    setGeneratingPlan(true);
    setError('');
    try {
      const created = await api.generateDailyPlan(accessToken, {
        available_minutes: totalAvailableMinutes,
      });
      setPlan(created);
      setDraftItems(created.items || []);
      showToast('Draft plan ready. Review, adjust, and approve when ready.');
    } catch (err) {
      setError(err.message || 'Failed to generate daily plan.');
    } finally {
      setGeneratingPlan(false);
    }
  };

  const moveItem = (index, dir) => {
    setDraftItems((prev) => {
      const next = [...prev];
      const target = index + dir;
      if (target < 0 || target >= next.length) return prev;
      [next[index], next[target]] = [next[target], next[index]];
      return next;
    });
  };

  const updateItem = (index, patch) => {
    setDraftItems((prev) => prev.map((item, i) => (i === index ? { ...item, ...patch } : item)));
  };

  const removeItem = (index) => {
    setDraftItems((prev) => prev.filter((_, i) => i !== index));
  };

  const handleSaveDraft = async () => {
    if (!plan?.id) return;
    if (draftItems.some((i) => !i.title?.trim())) {
      setError('Every plan item must have a non-empty title before saving.');
      return;
    }
    setSavingPlan(true);
    setError('');
    try {
      const payload = draftItems.map((i) => ({
        task_id: i.task_id || null,
        title: i.title,
        duration_minutes: Number(i.duration_minutes) || 30,
        priority: i.priority || 'medium',
        included: i.included !== false,
        notes: i.notes || '',
      }));
      const updated = await api.saveDailyPlanDraft(accessToken, plan.id, payload);
      setPlan(updated);
      setDraftItems(updated.items || []);
      showToast('Draft changes saved (still awaiting approval).');
    } catch (err) {
      setError(err.message || 'Failed to save draft.');
    } finally {
      setSavingPlan(false);
    }
  };

  const handleApprovePlan = async () => {
    if (!plan?.id) return;
    if (draftItems.some((i) => !i.title?.trim())) {
      setError('Every plan item must have a non-empty title before approving.');
      return;
    }
    setSavingPlan(true);
    setError('');
    try {
      const payload = draftItems.map((i) => ({
        task_id: i.task_id || null,
        title: i.title,
        duration_minutes: Number(i.duration_minutes) || 30,
        priority: i.priority || 'medium',
        included: i.included !== false,
        notes: i.notes || '',
      }));
      await api.saveDailyPlanDraft(accessToken, plan.id, payload);
      const approved = await api.approveDailyPlan(accessToken, plan.id);
      setPlan(approved);
      setDraftItems(approved.items || []);
      showToast('Daily plan approved and published to your Dashboard!');
    } catch (err) {
      setError(err.message || 'Failed to approve plan.');
    } finally {
      setSavingPlan(false);
    }
  };

  // --- NL Task actions ---
  const handleParseTask = async (e) => {
    e.preventDefault();
    if (!nlText.trim()) return;
    setParsing(true);
    setError('');
    try {
      const suggestion = await api.parseTaskNL(accessToken, nlText.trim());
      setParsedTask(suggestion);
    } catch (err) {
      setError(err.message || 'Failed to parse task.');
    } finally {
      setParsing(false);
    }
  };

  const handleConfirmCreateTask = async () => {
    if (!parsedTask) return;
    setParsing(true);
    setError('');
    try {
      await api.createTask(accessToken, {
        title: parsedTask.title,
        description: parsedTask.description || '',
        priority: parsedTask.priority || 'medium',
        due_at: parsedTask.due_at || null,
        estimated_minutes: parsedTask.estimated_minutes || null,
        category_id: parsedTask.category_id || null,
      });
      setParsedTask(null);
      setNlText('');
      showToast('Task created and saved to Supabase!');
    } catch (err) {
      setError(err.message || 'Failed to create task.');
    } finally {
      setParsing(false);
    }
  };

  // --- Accountability actions ---
  const handleCheckIn = async (e) => {
    e.preventDefault();
    setSubmittingAcc(true);
    setError('');
    try {
      await api.accountabilityCheckIn(accessToken, {
        task_id: accTaskId || null,
        reason_code: reasonCode,
        reason_details: reasonDetails.trim(),
      });
      setReasonDetails('');
      const refreshed = await api.listAccountability(accessToken);
      setAccHistory(refreshed || []);
      showToast('Check-in logged with a gentle recovery suggestion.');
    } catch (err) {
      setError(err.message || 'Failed to submit check-in.');
    } finally {
      setSubmittingAcc(false);
    }
  };

  const handleRecoveryDecision = async (recoveryId, decision) => {
    setError('');
    try {
      await api.decideRecoveryPlan(accessToken, recoveryId, decision);
      const refreshed = await api.listAccountability(accessToken);
      setAccHistory(refreshed || []);
      showToast(decision === 'approved' ? 'Recovery plan approved.' : 'Recovery plan declined.');
    } catch (err) {
      setError(err.message || 'Failed to update recovery plan.');
    }
  };

  // --- Coach & Goal breakdown ---
  const handleAskCoach = async (e) => {
    e.preventDefault();
    if (!chatMessage.trim()) return;
    setAskingCoach(true);
    setError('');
    try {
      const res = await api.askAssistant(accessToken, chatMessage.trim());
      setChatReply(res);
    } catch (err) {
      setError(err.message || 'Failed to reach AI coach.');
    } finally {
      setAskingCoach(false);
    }
  };

  const handleGoalBreakdown = async () => {
    if (!breakdownGoalId) return;
    setBreakingDown(true);
    setError('');
    try {
      const res = await api.suggestGoalBreakdown(accessToken, { goal_id: breakdownGoalId });
      setBreakdownResult(res);
    } catch (err) {
      setError(err.message || 'Failed to generate goal breakdown.');
    } finally {
      setBreakingDown(false);
    }
  };

  if (loading) {
    return <LoadingSpinner label="Loading AI Planner & Coach..." />;
  }

  return (
    <div className="space-y-6">
      <div>
        <div className="flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-brand-600 dark:text-brand-400" />
          <h2 className="text-xl font-bold tracking-tight text-slate-900 dark:text-white">
            AI Planner &amp; Productivity Coach
          </h2>
        </div>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          All AI requests run securely on the backend. Nothing changes without your explicit approval.
        </p>
      </div>

      {!aiStatus.openai_configured && (
        <div className="flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-200">
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0" />
          <div>
            <p className="font-semibold">OpenAI API key not configured yet</p>
            <p className="mt-0.5 text-xs opacity-90">
              Add <code>OPENAI_API_KEY=sk-...</code> to <code>backend/.env</code> and restart the
              FastAPI backend to activate AI planning, task parsing, accountability insights, and
              coaching. Existing approved plans and check-in history remain viewable below.
            </p>
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="flex gap-2 overflow-x-auto pb-1">
        {[
          { id: 'planner', label: 'Daily Planner', icon: Sparkles },
          { id: 'parse', label: 'Quick AI Task', icon: Wand2 },
          { id: 'accountability', label: 'Accountability', icon: HeartHandshake },
          { id: 'coach', label: 'AI Coach & Breakdown', icon: MessageSquare },
        ].map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id)}
            className={`inline-flex shrink-0 items-center gap-2 rounded-xl border px-3.5 py-2 text-sm font-medium transition ${
              tab === id
                ? 'border-brand-600 bg-brand-600 text-white'
                : 'border-slate-200 bg-white text-slate-600 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300'
            }`}
          >
            <Icon className="h-4 w-4" />
            {label}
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

      {/* TAB 1: DAILY PLANNER */}
      {tab === 'planner' && (
        <div className="space-y-5">
          <div className="lakshya-card flex flex-col gap-4 p-5 sm:flex-row sm:items-end sm:justify-between">
            <div className="space-y-2">
              <p className="text-sm font-medium text-slate-700 dark:text-slate-300">
                Available focus time today
              </p>
              <div className="flex flex-wrap items-center gap-3">
                <label className="flex items-center gap-2 text-sm text-slate-600 dark:text-slate-400">
                  <input
                    id="availHours"
                    type="number"
                    min={0}
                    max={16}
                    value={focusHours}
                    onChange={(e) => setFocusHours(Math.min(16, Math.max(0, Number(e.target.value) || 0)))}
                    className="lakshya-input w-20 text-center"
                  />
                  <span className="font-medium">hr</span>
                </label>
                <label className="flex items-center gap-2 text-sm text-slate-600 dark:text-slate-400">
                  <input
                    id="availMinutes"
                    type="number"
                    min={0}
                    max={59}
                    step={5}
                    value={focusMinutes}
                    onChange={(e) => setFocusMinutes(Math.min(59, Math.max(0, Number(e.target.value) || 0)))}
                    className="lakshya-input w-20 text-center"
                  />
                  <span className="font-medium">min</span>
                </label>
                <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
                  ({focusHours}h {focusMinutes}m · {totalAvailableMinutes} min total)
                </span>
              </div>
            </div>

            <button
              type="button"
              disabled={generatingPlan || !aiStatus.openai_configured}
              onClick={handleGeneratePlan}
              className="lakshya-btn-primary"
            >
              <Sparkles className="h-4 w-4" />
              {generatingPlan ? 'Analyzing workload...' : 'Generate Proposed Plan'}
            </button>
          </div>

          {plan && (
            <div className="lakshya-card space-y-4 p-6">
              <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <span
                    className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold uppercase ${
                      plan.status === 'approved'
                        ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300'
                        : 'bg-amber-50 text-amber-700 dark:bg-amber-950/50 dark:text-amber-300'
                    }`}
                  >
                    <ShieldCheck className="h-3 w-3" />
                    {plan.status === 'approved' ? 'Approved & Active' : 'Draft — Awaiting Approval'}
                  </span>
                  <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
                    {plan.ai_summary}
                  </p>
                </div>
              </div>

              <div className="space-y-2.5">
                {draftItems.map((item, idx) => (
                  <div
                    key={item.id || idx}
                    className={`flex flex-col gap-2.5 rounded-xl border p-3.5 sm:flex-row sm:items-center ${
                      item.included !== false
                        ? 'border-slate-200 bg-white dark:border-slate-700 dark:bg-slate-900'
                        : 'border-dashed border-slate-200 bg-slate-50 opacity-60 dark:border-slate-800 dark:bg-slate-950'
                    }`}
                  >
                    <input
                      type="checkbox"
                      checked={item.included !== false}
                      onChange={(e) => updateItem(idx, { included: e.target.checked })}
                      className="h-4 w-4 rounded border-slate-300 text-brand-600"
                    />
                    <input
                      className="lakshya-input flex-1 py-1.5 text-sm"
                      value={item.title}
                      onChange={(e) => updateItem(idx, { title: e.target.value })}
                    />
                    <input
                      type="number"
                      min={5}
                      max={480}
                      className="lakshya-input w-24 py-1.5 text-sm"
                      value={item.duration_minutes || 30}
                      onChange={(e) =>
                        updateItem(idx, { duration_minutes: Number(e.target.value) || 30 })
                      }
                    />
                    <div className="flex items-center gap-1">
                      <button type="button" onClick={() => moveItem(idx, -1)} className="rounded p-1.5 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800">
                        <ArrowUp className="h-4 w-4" />
                      </button>
                      <button type="button" onClick={() => moveItem(idx, 1)} className="rounded p-1.5 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800">
                        <ArrowDown className="h-4 w-4" />
                      </button>
                      <button type="button" onClick={() => removeItem(idx)} className="rounded p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600">
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>

              <div className="flex flex-wrap justify-end gap-2 border-t border-slate-100 pt-4 dark:border-slate-800">
                <button type="button" disabled={savingPlan} onClick={handleSaveDraft} className="lakshya-btn-secondary">
                  Save Draft
                </button>
                <button type="button" disabled={savingPlan} onClick={handleApprovePlan} className="lakshya-btn-primary">
                  <CheckCircle2 className="h-4 w-4" />
                  Approve Plan
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 2: NL TASK PARSING */}
      {tab === 'parse' && (
        <div className="lakshya-card space-y-4 p-6">
          <form onSubmit={handleParseTask} className="space-y-3">
            <label htmlFor="nlInput" className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Describe your task in plain language
            </label>
            <input
              id="nlInput"
              className="lakshya-input"
              placeholder='e.g. "Prepare presentation slides tomorrow at 5pm high priority 60 min"'
              value={nlText}
              onChange={(e) => setNlText(e.target.value)}
            />
            <button type="submit" disabled={parsing || !aiStatus.openai_configured} className="lakshya-btn-primary">
              <Wand2 className="h-4 w-4" />
              {parsing ? 'Parsing...' : 'Preview Task'}
            </button>
          </form>

          {parsedTask && (
            <div className="space-y-3 rounded-xl border border-brand-200 bg-brand-50/40 p-4 dark:border-brand-900/60 dark:bg-brand-950/20">
              <p className="text-xs font-semibold uppercase text-brand-700 dark:text-brand-300">
                Preview (not saved yet)
              </p>
              <p className="text-sm font-semibold text-slate-900 dark:text-white">{parsedTask.title}</p>
              <p className="text-xs text-slate-600 dark:text-slate-400">
                Priority: <strong className="capitalize">{parsedTask.priority}</strong>
                {parsedTask.estimated_minutes ? ` · ${parsedTask.estimated_minutes} min` : ''}
                {parsedTask.suggested_category ? ` · Category: ${parsedTask.suggested_category}` : ''}
                {parsedTask.due_at ? ` · Due: ${new Date(parsedTask.due_at).toLocaleString()}` : ''}
              </p>
              <button type="button" onClick={handleConfirmCreateTask} className="lakshya-btn-primary py-1.5 text-xs">
                Confirm &amp; Create Task
              </button>
            </div>
          )}
        </div>
      )}

      {/* TAB 3: ACCOUNTABILITY */}
      {tab === 'accountability' && (
        <div className="space-y-5">
          <form onSubmit={handleCheckIn} className="lakshya-card space-y-4 p-6">
            <div>
              <h3 className="text-base font-semibold text-slate-900 dark:text-white">
                Supportive Check-In
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Missing a task is data, not failure. Share what got in the way for a gentle recovery suggestion.
              </p>
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <select className="lakshya-input" value={accTaskId} onChange={(e) => setAccTaskId(e.target.value)}>
                <option value="">General check-in (optional task)</option>
                {tasks.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.title}
                  </option>
                ))}
              </select>

              <select className="lakshya-input" value={reasonCode} onChange={(e) => setReasonCode(e.target.value)}>
                {REASON_OPTIONS.map((r) => (
                  <option key={r.value} value={r.value}>
                    {r.label}
                  </option>
                ))}
              </select>
            </div>

            <textarea
              rows={2}
              className="lakshya-input resize-none"
              placeholder="Any extra context (optional)..."
              value={reasonDetails}
              onChange={(e) => setReasonDetails(e.target.value)}
            />

            <button type="submit" disabled={submittingAcc || !aiStatus.openai_configured} className="lakshya-btn-primary">
              <HeartHandshake className="h-4 w-4" />
              {submittingAcc ? 'Reflecting...' : 'Get Supportive Suggestion'}
            </button>
          </form>

          {accHistory.length > 0 && (
            <div className="space-y-3">
              {accHistory.map((log) => (
                <div key={log.id} className="lakshya-card space-y-2 p-5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold capitalize text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                      {log.reason_code.replace(/_/g, ' ')}
                    </span>
                  </div>
                  <p className="text-sm text-slate-700 dark:text-slate-200">{log.ai_recommendation}</p>

                  {log.recovery_plan && (
                    <div className="mt-2 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs dark:border-slate-800 dark:bg-slate-900">
                      <div>
                        <p className="font-semibold text-slate-800 dark:text-slate-200">
                          Recovery Plan: {log.recovery_plan.title}
                        </p>
                        <p className="capitalize text-slate-500">Status: {log.recovery_plan.status}</p>
                      </div>
                      {log.recovery_plan.status === 'proposed' && (
                        <div className="flex gap-2">
                          <button
                            type="button"
                            onClick={() => handleRecoveryDecision(log.recovery_plan.id, 'approved')}
                            className="lakshya-btn-primary py-1 text-xs"
                          >
                            Approve
                          </button>
                          <button
                            type="button"
                            onClick={() => handleRecoveryDecision(log.recovery_plan.id, 'rejected')}
                            className="lakshya-btn-secondary py-1 text-xs"
                          >
                            Decline
                          </button>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* TAB 4: COACH & GOAL BREAKDOWN */}
      {tab === 'coach' && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <form onSubmit={handleAskCoach} className="lakshya-card space-y-4 p-6">
            <h3 className="text-base font-semibold text-slate-900 dark:text-white">Ask Your Coach</h3>
            <textarea
              rows={3}
              className="lakshya-input resize-none"
              placeholder="e.g. Why am I falling behind this week, and what should I focus on next?"
              value={chatMessage}
              onChange={(e) => setChatMessage(e.target.value)}
            />
            <button type="submit" disabled={askingCoach || !aiStatus.openai_configured} className="lakshya-btn-primary">
              <MessageSquare className="h-4 w-4" />
              {askingCoach ? 'Thinking...' : 'Ask AI Coach'}
            </button>

            {chatReply && (
              <div className="space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm dark:border-slate-800 dark:bg-slate-900">
                <p className="whitespace-pre-wrap text-slate-800 dark:text-slate-200">{chatReply.reply}</p>
                {chatReply.suggested_next_steps?.length > 0 && (
                  <ul className="list-disc space-y-1 pl-5 text-xs text-slate-600 dark:text-slate-400">
                    {chatReply.suggested_next_steps.map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </form>

          <div className="lakshya-card space-y-4 p-6">
            <h3 className="text-base font-semibold text-slate-900 dark:text-white">
              AI 9×9 Goal Breakdown (Preview Only)
            </h3>
            <select
              className="lakshya-input"
              value={breakdownGoalId}
              onChange={(e) => setBreakdownGoalId(e.target.value)}
            >
              <option value="">Choose a goal to break down...</option>
              {goals.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.title}
                </option>
              ))}
            </select>
            <button
              type="button"
              disabled={breakingDown || !breakdownGoalId || !aiStatus.openai_configured}
              onClick={handleGoalBreakdown}
              className="lakshya-btn-secondary"
            >
              <Sparkles className="h-4 w-4" />
              {breakingDown ? 'Generating pillars...' : 'Suggest 8 Pillars'}
            </button>

            {breakdownResult && (
              <div className="max-h-72 space-y-2.5 overflow-y-auto pr-1">
                {breakdownResult.subgoals.map((sg) => (
                  <div key={sg.position} className="rounded-xl border border-slate-200 p-3 text-xs dark:border-slate-800">
                    <p className="font-semibold text-slate-900 dark:text-white">
                      {sg.position}. {sg.title}
                    </p>
                    <p className="mt-1 text-slate-500">{sg.actions.join(' · ')}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
