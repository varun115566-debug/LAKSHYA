export function BrandLogo({ showTagline = false, size = 'md' }) {
  const iconSize = size === 'lg' ? 'h-12 w-12' : 'h-9 w-9';
  const titleSize = size === 'lg' ? 'text-xl' : 'text-base';

  return (
    <div className="flex items-center gap-2.5">
      <div
        className={`${iconSize} flex shrink-0 items-center justify-center overflow-hidden rounded-xl bg-white p-0.5 shadow-sm ring-1 ring-slate-200/80 dark:ring-slate-700`}
      >
        <img
          src="/lakshya-logo.jpg"
          alt="LAKSHYA logo"
          className="h-full w-full object-contain"
        />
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
