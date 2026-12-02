"use client";

import { glossary, lessons } from "@/lib/course";
import { playAudio } from "@/lib/audio";

/** Course recordings by their written form, so any Javanese word in running text can be played. */
const norm = (s: string) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z\s-]/g, "").replace(/\s+/g, " ").trim();
const audioByText = new Map<string, string>();
for (const l of lessons)
  for (const it of [...l.items, ...l.dialogues.flatMap((d) => d.lines.map((ln) => ({ jv: ln.jv, a: ln.a })))])
    if (it.a && !audioByText.has(norm(it.jv))) audioByText.set(norm(it.jv), it.a);
for (const g of glossary) if (g.a && !audioByText.has(norm(g.jv))) audioByText.set(norm(g.jv), g.a);

/** A Javanese word or phrase in running text. Plays its recording when the course has one. */
export function Say({ children }: { children: string }) {
  const a = audioByText.get(norm(children));
  if (!a) return <span lang="jv" className="jv">{children}</span>;
  return (
    <button type="button" lang="jv" onClick={() => playAudio(a)} title="Play"
      className="jv inline-flex items-baseline gap-1 rounded underline decoration-accent/50 decoration-dotted underline-offset-4 hover:text-accent-strong hover:decoration-accent">
      {children}
      <svg viewBox="0 0 20 20" aria-hidden="true" className="h-3 w-3 self-center text-accent-strong"><path d="M6 4.5v11l9-5.5z" fill="currentColor" /></svg>
    </button>
  );
}
