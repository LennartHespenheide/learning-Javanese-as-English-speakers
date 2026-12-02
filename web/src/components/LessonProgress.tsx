"use client";

import { useReviews } from "@/lib/reviews";

/** "x of y in review" bar for a lesson card; client-only because review cards live in the browser/account. */
export function LessonProgress({ itemIds }: { itemIds: string[] }) {
  const { cards, ready } = useReviews();
  const n = ready ? itemIds.filter((id) => cards[id]).length : 0;
  const pct = itemIds.length ? Math.round((n / itemIds.length) * 100) : 0;
  return (
    <div className="mt-3" aria-label={`${n} of ${itemIds.length} items in review`}>
      <div className="h-1.5 overflow-hidden rounded-full bg-surface-2">
        <div className="h-full rounded-full bg-accent transition-all" style={{ width: `${pct}%` }} />
      </div>
      <p className="mt-1 text-xs text-muted">{n > 0 ? `${n} of ${itemIds.length} in review` : `${itemIds.length} items`}</p>
    </div>
  );
}
