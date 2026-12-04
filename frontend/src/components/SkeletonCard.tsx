export function SkeletonCard({ rows = 3 }: { rows?: number }) {
  return (
    <div className="sp-card p-4 animate-pulse space-y-2.5" aria-busy="true" aria-label="Loading content">
      <div className="h-3.5 w-1/3 rounded-md bg-[var(--bg-subtle)]" />
      {Array.from({ length: rows }).map((_, idx) => (
        <div key={idx} className="h-3 rounded-md bg-[var(--bg-subtle)]/80" style={{ width: `${90 - idx * 12}%` }} />
      ))}
    </div>
  )
}

export function SkeletonTable({ rows = 5 }: { rows?: number }) {
  return (
    <div className="sp-card p-4 space-y-3 animate-pulse" aria-busy="true" aria-label="Loading table">
      <div className="h-4 w-48 rounded-md bg-[var(--bg-subtle)]" />
      {Array.from({ length: rows }).map((_, idx) => (
        <div key={idx} className="flex items-center justify-between gap-4 py-2 border-t border-[var(--border-subtle)]">
          <div className="h-3.5 w-40 rounded-md bg-[var(--bg-subtle)]" />
          <div className="h-3.5 w-24 rounded-md bg-[var(--bg-subtle)]/80" />
          <div className="h-3.5 w-20 rounded-md bg-[var(--bg-subtle)]/80" />
        </div>
      ))}
    </div>
  )
}
