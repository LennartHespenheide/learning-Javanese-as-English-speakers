"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import type { Item } from "@/lib/course";
import { playAudio } from "@/lib/audio";
import { useReviews } from "@/lib/reviews";
import { track } from "@/lib/analytics";
import { PlayIcon, ReviewToggle } from "@/components/ItemRow";

type QType = "listen" | "meaning" | "recall";
type Question = { type: QType; item: Item; options: Item[] };

const shuffle = <T,>(a: T[]) => {
  const b = [...a];
  for (let i = b.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [b[i], b[j]] = [b[j], b[i]];
  }
  return b;
};

function makeQuestions(items: Item[], pool: Item[], count = 10): Question[] {
  const usable = items.filter((i) => i.en && i.jv);
  const picked = shuffle(usable).slice(0, count);
  return picked.map((item) => {
    const types: QType[] = item.a ? ["listen", "listen", "meaning", "recall"] : ["meaning", "recall"];
    const type = types[Math.floor(Math.random() * types.length)];
    const field = type === "recall" ? "jv" : "en";
    const same = (x: Item) => x[field].trim().toLowerCase() === item[field].trim().toLowerCase();
    const candidates = shuffle(items.filter((x) => x.id !== item.id && !same(x)));
    const sameKind = candidates.filter((x) => x.k === item.k);
    let distractors = [...sameKind, ...candidates.filter((x) => x.k !== item.k)];
    if (distractors.length < 3) distractors = [...distractors, ...shuffle(pool.filter((x) => x.id !== item.id && !same(x)))];
    const seen = new Set<string>([item[field].toLowerCase()]);
    const opts: Item[] = [];
    for (const d of distractors) {
      const k = d[field].toLowerCase();
      if (!seen.has(k)) { seen.add(k); opts.push(d); }
      if (opts.length === 3) break;
    }
    return { type, item, options: shuffle([item, ...opts]) };
  });
}

export function Practice({ lessonN, items, pool }: { lessonN: number; items: Item[]; pool: Item[] }) {
  const [qs, setQs] = useState<Question[] | null>(null);
  const [i, setI] = useState(0);
  const [picked, setPicked] = useState<string | null>(null);
  const [missed, setMissed] = useState<Item[]>([]);
  const [score, setScore] = useState(0);
  const { add, has } = useReviews();

  const start = useCallback(() => {
    setQs(makeQuestions(items, pool));
    setI(0); setPicked(null); setMissed([]); setScore(0);
    track("practice_start", { lesson: lessonN });
  }, [items, pool, lessonN]);

  const q = qs?.[i];
  useEffect(() => {
    if (q?.type === "listen") playAudio(q.item.a);
  }, [q]);

  if (!qs) {
    // Questions are random, so they are built when the learner starts (in the browser), not during rendering.
    return (
      <div className="rounded-2xl border border-line bg-surface p-6 text-center">
        <p className="text-muted">10 quick questions: listen, read and recall. Nothing is added to your review unless you choose to.</p>
        <button type="button" onClick={start} className="mt-4 rounded-full bg-accent px-6 py-2.5 font-semibold text-accent-fg" autoFocus>
          Start
        </button>
      </div>
    );
  }

  if (!q) {
    const toAdd = missed.filter((m) => !has(m.id));
    return (
      <div className="space-y-6">
        <div className="rounded-2xl border border-line bg-surface p-6 text-center">
          <p className="text-sm font-semibold uppercase tracking-wider text-accent-strong">Done</p>
          <p className="mt-1 font-display text-5xl font-semibold">{score} / {qs.length}</p>
          <p className="mt-2 text-muted">{score === qs.length ? "Perfect. Sae sanget!" : "Keep going, the review will help with the rest."}</p>
        </div>
        {missed.length > 0 && (
          <div>
            <div className="mb-2 flex items-center justify-between gap-3">
              <h2 className="font-display text-xl font-semibold">Missed this time</h2>
              {toAdd.length > 0 && (
                <button type="button" onClick={() => toAdd.forEach((m) => add(m.id))} className="rounded-full border border-accent px-3 py-1.5 text-sm font-semibold text-accent-strong">
                  + Add all {toAdd.length} to review
                </button>
              )}
            </div>
            <ul className="rounded-2xl border border-line bg-surface px-3">
              {missed.map((m) => (
                <li key={m.id} className="group flex items-center gap-3 border-b border-line py-3 last:border-b-0">
                  <div className="min-w-0 flex-1">
                    <p className="font-medium">{m.jv}</p>
                    <p className="text-sm text-muted">{m.en}</p>
                  </div>
                  <ReviewToggle itemId={m.id} label={m.jv} />
                </li>
              ))}
            </ul>
          </div>
        )}
        <div className="flex gap-2">
          <button type="button" onClick={start} className="rounded-full bg-accent px-5 py-2.5 font-semibold text-accent-fg">Practice again</button>
          <Link href={`/lesson/${lessonN}`} className="rounded-full border border-line px-5 py-2.5 text-muted hover:text-fg">Back to lesson</Link>
        </div>
      </div>
    );
  }

  const field = q.type === "recall" ? "jv" : "en";
  const answered = picked !== null;
  const choose = (opt: Item) => {
    if (answered) return;
    setPicked(opt.id);
    const right = opt.id === q.item.id;
    if (right) setScore((s) => s + 1);
    else setMissed((m) => [...m, q.item]);
    if (q.type !== "listen") playAudio(q.item.a);
  };

  return (
    <div className="space-y-5">
      <div className="flex items-center gap-3 text-sm text-muted">
        <span>Question {i + 1} of {qs.length}</span>
        <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-surface-2">
          <div className="h-full bg-accent transition-all" style={{ width: `${(i / qs.length) * 100}%` }} />
        </div>
      </div>

      <div className="rounded-2xl border border-line bg-surface p-6 text-center">
        {q.type === "listen" && (
          <>
            <button type="button" onClick={() => playAudio(q.item.a)} aria-label="Play again"
              className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-accent text-accent-fg">
              <span className="scale-150"><PlayIcon /></span>
            </button>
            <p className="mt-3 text-muted">What does this mean?</p>
          </>
        )}
        {q.type === "meaning" && (
          <>
            <p className="font-display text-3xl font-semibold">{q.item.jv}</p>
            <p className="mt-2 text-muted">What does this mean?</p>
          </>
        )}
        {q.type === "recall" && (
          <>
            <p className="font-display text-2xl font-semibold">{q.item.en}</p>
            <p className="mt-2 text-muted">Which is the Javanese (Krama)?</p>
          </>
        )}
      </div>

      <ul className="grid gap-2">
        {q.options.map((opt) => {
          const isRight = opt.id === q.item.id;
          const state = !answered ? "idle" : isRight ? "right" : opt.id === picked ? "wrong" : "dim";
          return (
            <li key={opt.id}>
              <button
                type="button"
                onClick={() => choose(opt)}
                disabled={answered}
                className={`w-full rounded-xl border px-4 py-3 text-left transition
                  ${state === "idle" ? "border-line bg-surface hover:border-accent" : ""}
                  ${state === "right" ? "border-good bg-good/10 font-semibold" : ""}
                  ${state === "wrong" ? "border-bad bg-bad/10" : ""}
                  ${state === "dim" ? "border-line opacity-50" : ""}`}
              >
                {opt[field]}
              </button>
            </li>
          );
        })}
      </ul>

      {answered && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-surface-2 p-4">
          <div className="group flex min-w-0 flex-1 items-center gap-3">
            <div className="min-w-0">
              <p className="font-semibold">{q.item.jv}</p>
              <p className="text-sm text-muted">{q.item.en}</p>
            </div>
            <ReviewToggle itemId={q.item.id} label={q.item.jv} />
          </div>
          <button type="button" onClick={() => { setI(i + 1); setPicked(null); }}
            className="rounded-full bg-accent px-5 py-2 font-semibold text-accent-fg" autoFocus>
            {i + 1 < qs.length ? "Next" : "See result"}
          </button>
        </div>
      )}
    </div>
  );
}
