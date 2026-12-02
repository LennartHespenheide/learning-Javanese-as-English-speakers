"use client";

import { useEffect, useState } from "react";

/** Sticky bar under the site header: the lesson's steps, with the one you're reading marked. */
export function StepNav({ steps }: { steps: { id: string; label: string }[] }) {
  const [active, setActive] = useState(steps[0]?.id);

  useEffect(() => {
    const els = steps.map((s) => document.getElementById(s.id)).filter((e): e is HTMLElement => Boolean(e));
    const obs = new IntersectionObserver(
      (entries) => {
        const vis = entries.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
        if (vis[0]) setActive(vis[0].target.id);
      },
      { rootMargin: "-120px 0px -55% 0px" },
    );
    els.forEach((e) => obs.observe(e));
    return () => obs.disconnect();
  }, [steps]);

  return (
    <nav aria-label="Lesson steps" className="sticky top-[57px] z-10 -mx-4 border-b border-line bg-bg/95 px-4 backdrop-blur">
      <ol className="flex gap-1 overflow-x-auto">
        {steps.map((s, i) => {
          const on = s.id === active;
          return (
            <li key={s.id}>
              <a href={`#${s.id}`} aria-current={on ? "step" : undefined}
                className={`flex items-center gap-2 whitespace-nowrap border-b-2 px-3 py-3 text-sm font-semibold transition
                  ${on ? "border-accent text-fg" : "border-transparent text-muted hover:text-fg"}`}>
                <span className={`flex h-5 w-5 items-center justify-center rounded-full text-[11px] tabular-nums ${on ? "bg-accent text-accent-fg" : "border border-line"}`}>{i + 1}</span>
                {s.label}
              </a>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
