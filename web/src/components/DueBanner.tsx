"use client";

import Link from "next/link";
import { useReviews } from "@/lib/reviews";

export function DueBanner() {
  const { dueIds, ready, cards } = useReviews();
  if (!ready) return null;
  const total = Object.keys(cards).length;
  if (total === 0) {
    return (
      <p className="mb-6 rounded-2xl border border-dashed border-line px-4 py-3 text-sm text-muted">
        Your review is empty. Open a lesson and press <span className="font-semibold text-fg">+ Review</span> on words
        you want to remember.
      </p>
    );
  }
  return (
    <Link
      href="/review"
      className="mb-6 flex items-center justify-between rounded-2xl bg-accent px-5 py-4 text-accent-fg transition hover:opacity-95"
    >
      <span>
        <span className="block text-lg font-semibold">
          {dueIds.length > 0 ? `${dueIds.length} to review today` : "All caught up today"}
        </span>
        <span className="text-sm opacity-90">{total} items in your review</span>
      </span>
      <span aria-hidden="true" className="text-2xl">→</span>
    </Link>
  );
}
