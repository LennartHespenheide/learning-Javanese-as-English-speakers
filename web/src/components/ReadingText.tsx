"use client";

import { useMemo, useState } from "react";
import { buildWordIndex, getItem, normalizeWord } from "@/lib/course";
import { useReviews } from "@/lib/reviews";
import { playAudio } from "@/lib/audio";

let INDEX: Record<string, string> | null = null;
const wordIndex = () => (INDEX ??= buildWordIndex());

const canHover = () => typeof window !== "undefined" && window.matchMedia("(hover: hover)").matches;

function Lemma({ text, itemId, open, setOpen }: { text: string; itemId: string; open: boolean; setOpen: (v: boolean) => void }) {
  const { has, toggle, ready } = useReviews();
  const item = getItem(itemId)!;
  const added = ready && has(itemId);
  return (
    <span className="group relative inline-block" onMouseLeave={() => setOpen(false)}>
      <span
        role="button"
        tabIndex={0}
        className="lemma"
        data-added={added}
        aria-label={`${text}: ${item.en}. ${added ? "In review, activate to remove" : "Activate to add to review"}`}
        onClick={() => {
          if (item.a) playAudio(item.a);
          if (canHover()) toggle(itemId);
          else setOpen(!open);
        }}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            toggle(itemId);
          }
        }}
      >
        {text}
      </span>
      <span
        className={`absolute bottom-full left-1/2 z-10 mb-1 w-max font-sans max-w-[16rem] -translate-x-1/2 rounded-xl border border-line bg-surface px-3 py-2 text-left text-sm shadow-lg
          ${open ? "block" : "hidden"} [@media(hover:hover)]:group-hover:block`}
      >
        <span className="block font-semibold text-fg">{item.jv}</span>
        <span className="block text-muted">{item.en}</span>
        <button
          type="button"
          className={`mt-1.5 text-xs font-semibold ${added ? "text-good" : "text-accent-strong"}`}
          onClick={(e) => {
            e.stopPropagation();
            toggle(itemId);
          }}
        >
          {added ? "✓ In review · remove" : canHover() ? "Click the word to add to review" : "+ Add to review"}
        </button>
      </span>
    </span>
  );
}

export function ReadingText({ jv, en }: { jv: string[]; en: string[] }) {
  const [open, setOpen] = useState<string | null>(null);
  const idx = wordIndex();
  const paras = useMemo(
    () => jv.map((p) => p.split(/([A-Za-zÀ-ÿ]+(?:-[A-Za-zÀ-ÿ]+)*)/g)),
    [jv],
  );

  if (!jv.length && !en.length) return null;

  return (
    <div className="space-y-4">
      {jv.length > 0 && (
        <>
          <p className="text-sm text-muted">
            Words with a dotted underline are in the course. Hover to see the meaning, click to add them to your review.
          </p>
          {paras.map((parts, pi) => (
            <p key={pi} className="font-display text-lg leading-relaxed">
              {parts.map((tok, ti) => {
                const id = ti % 2 === 1 ? idx[normalizeWord(tok)] : undefined;
                if (!id) return <span key={ti}>{tok}</span>;
                const k = `${pi}-${ti}`;
                return <Lemma key={k} text={tok} itemId={id} open={open === k} setOpen={(v) => setOpen(v ? k : null)} />;
              })}
            </p>
          ))}
        </>
      )}
      {en.length > 0 && (
        <details className="rounded-2xl border border-line bg-surface px-4 py-3" open={!jv.length}>
          <summary className="cursor-pointer text-sm font-semibold text-accent-strong">
            {jv.length ? "Show English" : "Culture note (English)"}
          </summary>
          <div className="mt-3 space-y-3 text-muted">
            {en.map((p, i) => (
              <p key={i}>{p}</p>
            ))}
          </div>
        </details>
      )}
    </div>
  );
}
