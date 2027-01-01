import { Check, Link2, Repeat, ZoomIn } from 'lucide-react';

// Dynamic 3×3 index ordering: 8 surrounding slots around a center cell.
// 9 outer blocks × 9 inner cells = 81 visual cells backed by 73 unique entries.
const GRID_ORDER = [1, 2, 3, 4, 'center', 5, 6, 7, 8];

const PILLAR_STYLES = {
  1: 'border-indigo-200 bg-indigo-50/70 text-indigo-900 dark:border-indigo-900/60 dark:bg-indigo-950/40 dark:text-indigo-200',
  2: 'border-sky-200 bg-sky-50/70 text-sky-900 dark:border-sky-900/60 dark:bg-sky-950/40 dark:text-sky-200',
  3: 'border-emerald-200 bg-emerald-50/70 text-emerald-900 dark:border-emerald-900/60 dark:bg-emerald-950/40 dark:text-emerald-200',
  4: 'border-teal-200 bg-teal-50/70 text-teal-900 dark:border-teal-900/60 dark:bg-teal-950/40 dark:text-teal-200',
  5: 'border-amber-200 bg-amber-50/70 text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-200',
  6: 'border-rose-200 bg-rose-50/70 text-rose-900 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-200',
  7: 'border-violet-200 bg-violet-50/70 text-violet-900 dark:border-violet-900/60 dark:bg-violet-950/40 dark:text-violet-200',
  8: 'border-orange-200 bg-orange-50/70 text-orange-900 dark:border-orange-900/60 dark:bg-orange-950/40 dark:text-orange-200',
};

function getSubgoalByPos(chart, pos) {
  return (chart?.subgoals || []).find((s) => s.position === pos) || null;
}

function getActionByPos(subgoal, pos) {
  return (subgoal?.actions || []).find((a) => a.position === pos) || null;
}

export function MandalaChart({
  chart,
  focusedBlock,
  onFocusBlock,
  onSelectCenter,
  onSelectSubgoal,
  onSelectAction,
  compact = false,
}) {
  if (!chart) return null;

  const renderCenterBlock = (large = false) => (
    <div
      className={`grid w-full grid-cols-3 rounded-2xl border-2 border-brand-500/50 bg-brand-50/40 dark:border-brand-500/40 dark:bg-brand-950/20 ${
        large ? 'gap-2 p-2 sm:gap-2.5 sm:p-3' : 'gap-1.5 p-1.5'
      }`}
    >
      {GRID_ORDER.map((slot) => {
        if (slot === 'center') {
          return (
            <button
              key="main-center"
              type="button"
              onClick={() => onSelectCenter(chart)}
              className={`flex min-w-0 flex-col items-center justify-center rounded-xl bg-brand-600 text-center text-white shadow-sm transition hover:bg-brand-700 ${
                large ? 'aspect-square min-h-[88px] p-2 sm:min-h-[112px] sm:p-4' : 'min-h-[64px] p-2'
              }`}
            >
              <span
                className={`line-clamp-3 break-words font-bold leading-tight ${
                  large ? 'text-xs sm:text-base' : 'text-[10px] sm:text-[11px]'
                }`}
              >
                {chart.center_label || chart.title}
              </span>
              <span className={`mt-1 font-semibold opacity-90 ${large ? 'text-[11px] sm:text-xs' : 'text-[9px]'}`}>
                {Number(chart.progress_pct || 0)}%
              </span>
            </button>
          );
        }

        const subgoal = getSubgoalByPos(chart, slot);
        const progress = Number(subgoal?.progress_pct || 0);
        return (
          <button
            key={`overview-sg-${slot}`}
            type="button"
            onClick={() => (large && subgoal ? onFocusBlock(slot) : onSelectSubgoal(slot, subgoal))}
            className={`group relative flex min-w-0 flex-col items-center justify-center rounded-xl border text-center transition hover:shadow-sm ${
              large ? 'aspect-square min-h-[88px] p-1.5 sm:min-h-[112px] sm:p-3' : 'min-h-[64px] p-1.5'
            } ${
              subgoal
                ? PILLAR_STYLES[slot]
                : 'border-dashed border-slate-300 bg-white/80 text-slate-400 hover:border-brand-400 dark:border-slate-700 dark:bg-slate-900/60'
            }`}
          >
            <span
              className={`line-clamp-2 break-words font-semibold leading-tight ${
                large ? 'text-[11px] sm:text-sm' : 'text-[9.5px] sm:text-[10px]'
              }`}
            >
              {subgoal ? subgoal.title : `+ Pillar ${slot}`}
            </span>
            {subgoal && (
              <div className={`mt-1.5 w-full px-1 ${large ? 'max-w-[120px]' : ''}`}>
                <div className="h-1 w-full overflow-hidden rounded-full bg-black/10 dark:bg-white/15">
                  <div
                    className="h-full rounded-full bg-current transition-all"
                    style={{ width: `${Math.min(100, Math.max(0, progress))}%` }}
                  />
                </div>
                <span className={`mt-0.5 block font-semibold opacity-80 ${large ? 'text-[10px] sm:text-[11px]' : 'text-[8.5px]'}`}>
                  {progress}%
                </span>
              </div>
            )}
            {large && subgoal && (
              <ZoomIn className="absolute right-1.5 top-1.5 h-3.5 w-3.5 opacity-0 transition group-hover:opacity-70" />
            )}
          </button>
        );
      })}
    </div>
  );

  const renderActionBlock = (blockPos, large = false) => {
    const subgoal = getSubgoalByPos(chart, blockPos);
    const pillarTone = PILLAR_STYLES[blockPos];

    return (
      <div
        key={`block-${blockPos}`}
        className={`grid w-full grid-cols-3 rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900 ${
          large ? 'gap-2 p-2 sm:gap-2.5 sm:p-3' : 'gap-1 p-1.5'
        }`}
      >
        {GRID_ORDER.map((slot) => {
          if (slot === 'center') {
            return (
              <button
                key={`block-${blockPos}-center`}
                type="button"
                onClick={() => onSelectSubgoal(blockPos, subgoal)}
                className={`flex min-w-0 flex-col items-center justify-center rounded-xl border text-center transition hover:brightness-95 ${
                  large ? 'aspect-square min-h-[88px] p-1.5 sm:min-h-[112px] sm:p-3' : 'min-h-[64px] p-1.5'
                } ${
                  subgoal
                    ? pillarTone
                    : 'border-dashed border-slate-300 bg-slate-50 text-slate-400 dark:border-slate-700 dark:bg-slate-950'
                }`}
              >
                <span
                  className={`line-clamp-2 break-words font-bold leading-tight ${
                    large ? 'text-[11px] sm:text-sm' : 'text-[9.5px] sm:text-[10px]'
                  }`}
                >
                  {subgoal ? subgoal.title : `Pillar ${blockPos}`}
                </span>
                {subgoal && (
                  <span className={`mt-1 font-semibold opacity-80 ${large ? 'text-[10px] sm:text-xs' : 'text-[8.5px]'}`}>
                    {Number(subgoal.progress_pct || 0)}%
                  </span>
                )}
              </button>
            );
          }

          const action = subgoal ? getActionByPos(subgoal, slot) : null;
          const done = Boolean(action?.is_completed);

          return (
            <button
              key={`block-${blockPos}-action-${slot}`}
              type="button"
              onClick={() => {
                if (!subgoal) {
                  onSelectSubgoal(blockPos, null);
                } else {
                  onSelectAction(subgoal, slot, action);
                }
              }}
              className={`relative flex min-w-0 flex-col items-center justify-center rounded-xl border text-center transition ${
                large ? 'aspect-square min-h-[88px] p-1.5 sm:min-h-[112px] sm:p-3' : 'min-h-[64px] p-1'
              } ${
                action
                  ? done
                    ? 'border-emerald-200 bg-emerald-50/80 text-emerald-900 dark:border-emerald-900/60 dark:bg-emerald-950/40 dark:text-emerald-200'
                    : 'border-slate-200 bg-slate-50/80 text-slate-800 hover:border-brand-400 hover:bg-brand-50/40 dark:border-slate-700 dark:bg-slate-800/60 dark:text-slate-100'
                  : 'border-dashed border-slate-200 bg-slate-50/40 text-slate-400 hover:border-slate-300 dark:border-slate-800 dark:bg-slate-950/40'
              }`}
            >
              {action ? (
                <>
                  <span
                    className={`line-clamp-3 break-words font-medium leading-tight ${
                      done ? 'line-through decoration-emerald-600/60 opacity-85' : ''
                    } ${large ? 'text-[10.5px] sm:text-sm' : 'text-[9px]'}`}
                  >
                    {action.title}
                  </span>
                  <div className="mt-1 flex items-center gap-1 opacity-75">
                    {done && <Check className={large ? 'h-3 w-3 text-emerald-600 sm:h-3.5 sm:w-3.5' : 'h-2.5 w-2.5 text-emerald-600'} />}
                    {action.action_type === 'recurring' && (
                      <Repeat className={large ? 'h-2.5 w-2.5 sm:h-3 sm:w-3' : 'h-2 w-2'} title="Recurring action" />
                    )}
                    {action.linked_task_count > 0 && (
                      <span className="inline-flex items-center gap-0.5 text-[8.5px] font-semibold">
                        <Link2 className={large ? 'h-2.5 w-2.5 sm:h-3 sm:w-3' : 'h-2 w-2'} />
                        {large ? action.linked_task_count : ''}
                      </span>
                    )}
                  </div>
                </>
              ) : (
                <span className={large ? 'text-xs' : 'text-[9px]'}>
                  {subgoal ? `+${slot}` : '·'}
                </span>
              )}
            </button>
          );
        })}
      </div>
    );
  };

  // Zoomed 3×3 Focus mode (ideal for mobile or deep editing)
  if (compact || focusedBlock !== null) {
    if (focusedBlock === 'center' || focusedBlock === null) {
      return renderCenterBlock(true);
    }
    return renderActionBlock(focusedBlock, true);
  }

  // Full 9×9 Mandala Matrix (contained horizontal scroll so mobile viewport stays mobile-scaled!)
  return (
    <div className="w-full max-w-full overflow-x-auto pb-2">
      <div className="grid min-w-[780px] grid-cols-3 gap-2.5">
        {GRID_ORDER.map((blockSlot) =>
          blockSlot === 'center' ? renderCenterBlock(false) : renderActionBlock(blockSlot, false),
        )}
      </div>
    </div>
  );
}
