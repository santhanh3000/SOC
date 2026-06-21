// Route-level loading state for every portal screen (server components fetch before first paint).
// A calm skeleton beats a blank white page for a console a skeptical analyst is judging.

export default function Loading() {
  return (
    <div className="space-y-4" aria-busy="true" aria-label="Loading">
      <div className="h-6 w-48 animate-pulse rounded bg-surface-3" />
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="h-24 animate-pulse rounded-lg border border-border bg-surface-2" />
        ))}
      </div>
      <div className="h-64 animate-pulse rounded-lg border border-border bg-surface-2" />
      <span className="sr-only">Loading…</span>
    </div>
  );
}
