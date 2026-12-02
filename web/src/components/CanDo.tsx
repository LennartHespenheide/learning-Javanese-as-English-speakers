"use client";

import { useSyncExternalStore } from "react";

/** The lesson's can-do goals as a checklist. Ticks are kept in this browser; both copies on the page stay in sync. */
const EVENT = "keminter:cando";
const key = (lesson: number) => `keminter:cando:L${String(lesson).padStart(2, "0")}`;

function read(lesson: number): string {
  try {
    return localStorage.getItem(key(lesson)) ?? "[]";
  } catch {
    return "[]";
  }
}

function subscribe(cb: () => void) {
  window.addEventListener(EVENT, cb);
  window.addEventListener("storage", cb);
  return () => {
    window.removeEventListener(EVENT, cb);
    window.removeEventListener("storage", cb);
  };
}

export function CanDo({ lesson, goals, title }: { lesson: number; goals: string[]; title: string }) {
  const raw = useSyncExternalStore(subscribe, () => read(lesson), () => "[]");
  const done = new Set<number>(JSON.parse(raw) as number[]);

  const flip = (i: number) => {
    const next = new Set(done);
    if (next.has(i)) next.delete(i);
    else next.add(i);
    try {
      localStorage.setItem(key(lesson), JSON.stringify([...next]));
    } catch {
      /* storage blocked: the tick lasts until reload */
    }
    window.dispatchEvent(new Event(EVENT));
  };

  return (
    <div>
      <div className="flex items-baseline justify-between gap-4">
        <h2 className="font-display text-lg font-bold">{title}</h2>
        <span className="text-sm tabular-nums text-muted">{done.size} of {goals.length}</span>
      </div>
      <ul className="mt-2 space-y-1">
        {goals.map((g, i) => (
          <li key={i}>
            <label className="flex cursor-pointer items-start gap-3 rounded-lg py-1.5">
              <input type="checkbox" checked={done.has(i)} onChange={() => flip(i)}
                className="mt-0.5 h-5 w-5 shrink-0 cursor-pointer accent-[var(--accent)]" />
              <span className={done.has(i) ? "text-muted line-through decoration-accent/60" : ""}>{g}</span>
            </label>
          </li>
        ))}
      </ul>
    </div>
  );
}
