export function BrandLogo({ showTagline = false, size = 'md' }) {
  const iconSize = size === 'lg' ? 'h-10 w-10' : 'h-8 w-8';
  const titleSize = size === 'lg' ? 'text-xl' : 'text-base';

  return (
    <div className="flex items-center gap-2.5">
      <div
        className={`${iconSize} flex shrink-0 items-center justify-center rounded-xl bg-brand-600 text-white shadow-sm`}
      >
        <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2">
          <circle cx="12" cy="12" r="8.5" strokeOpacity="0.45" />
          <circle cx="12" cy="12" r="4.5" />
          <circle cx="12" cy="12" r="1.4" fill="currentColor" stroke="none" />
        </svg>
      </div>
      <div className="min-w-0">
        <p className={`${titleSize} font-bold tracking-tight text-slate-900 dark:text-white`}>
          LAKSHYA
        </p>
        {showTagline && (
          <p className="truncate text-xs text-slate-500 dark:text-slate-400">
            Your Goals. Your Actions. Your Progress.
          </p>
        )}
      </div>
    </div>
  );
}
