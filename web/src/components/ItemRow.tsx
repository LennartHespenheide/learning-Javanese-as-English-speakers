"use client";

import type { Item } from "@/lib/course";
import { playAudio } from "@/lib/audio";
import { useReviews } from "@/lib/reviews";

export function PlayIcon() {
  return (
    <svg viewBox="0 0 20 20" aria-hidden="true" className="h-4 w-4">
      <path d="M6 4.5v11l9-5.5z" fill="currentColor" />
    </svg>
  );
}

/** Keep for review: a quiet bookmark icon (filled when kept). */
export function ReviewToggle({ itemId, label }: { itemId: string; label: string }) {
  const { has, toggle, ready } = useReviews();
  const added = ready && has(itemId);
  return (
    <button
      type="button"
      onClick={(e) => {
        e.stopPropagation();
        toggle(itemId);
      }}
      aria-pressed={added}
      aria-label={added ? `Remove “${label}” from review` : `Keep “${label}” for review`}
      title={added ? "In your review" : "Keep for review"}
      className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full transition
        ${added ? "text-accent" : "text-muted opacity-60 hover:text-fg hover:opacity-100 group-hover:opacity-100"}`}
    >
      <svg viewBox="0 0 20 20" aria-hidden="true" className="h-5 w-5">
        <path d="M5.5 3.5h9v13l-4.5-3.2-4.5 3.2z" fill={added ? "currentColor" : "none"} stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
      </svg>
    </button>
  );
}

export function ItemRow({ item }: { item: Item }) {
  const playable = Boolean(item.a);
  return (
    <li
      className={`group flex items-center gap-3 border-b border-line py-3 last:border-b-0 ${playable ? "cursor-pointer" : ""}`}
      onClick={() => playable && playAudio(item.a)}
    >
      {playable ? (
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            playAudio(item.a);
          }}
          aria-label={`Play “${item.jv}”`}
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-line text-accent-strong hover:border-accent hover:bg-accent hover:text-accent-fg"
        >
          <PlayIcon />
        </button>
      ) : (
        null
      )}
      <div className="min-w-0 flex-1">
        <p lang="jv" className={`jv leading-snug ${item.k === "s" ? "text-lg" : "text-xl"}`}>{item.jv}</p>
        <p className="text-sm leading-snug text-muted">{item.en}</p>
      </div>
      <ReviewToggle itemId={item.id} label={item.jv} />
    </li>
  );
}

export function ItemList({ items }: { items: Item[] }) {
  return (
    <ul className="border-t border-line">
      {items.map((it) => (
        <ItemRow key={it.id} item={it} />
      ))}
    </ul>
  );
}
