// A server-safe offset pager (DEOWL_REVIEW §2): "X–Y of total" + Previous/Next, so a list that
// exceeds one server page is never silently truncated. Renders nothing when there is only one page.
// The href builder lets each page keep its own filters/tenant in the query string.

import Link from "next/link";

import { cn } from "@/components/ui";

export function Pagination({
  offset,
  count,
  total,
  pageSize,
  hrefFor,
}: {
  offset: number;
  count: number;
  total: number;
  pageSize: number;
  hrefFor: (offset: number) => string;
}) {
  const hasPrev = offset > 0;
  const hasNext = offset + pageSize < total;
  if (!hasPrev && !hasNext) return null;
  const linkClass = (enabled: boolean) =>
    cn(
      "rounded border border-border px-2.5 py-1 text-ink-muted transition hover:bg-surface-2",
      !enabled && "pointer-events-none opacity-40",
    );
  return (
    <div className="flex items-center justify-between text-sm">
      <span className="text-ink-faint">
        {count ? `${offset + 1}–${offset + count}` : "0"} of {total}
      </span>
      <div className="flex gap-2">
        <Link
          href={hasPrev ? hrefFor(Math.max(0, offset - pageSize)) : "#"}
          aria-disabled={!hasPrev}
          className={linkClass(hasPrev)}
        >
          Previous
        </Link>
        <Link
          href={hasNext ? hrefFor(offset + pageSize) : "#"}
          aria-disabled={!hasNext}
          className={linkClass(hasNext)}
        >
          Next
        </Link>
      </div>
    </div>
  );
}
