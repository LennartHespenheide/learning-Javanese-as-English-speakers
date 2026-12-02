"use client";

import { useState } from "react";
import { getItem } from "@/lib/course";
import { playAudio } from "@/lib/audio";
import { useReviews } from "@/lib/reviews";
import { track } from "@/lib/analytics";

/** The home tagline as the first exercise: every word can be tapped, heard and kept for review. */
const WORDS: { id: string; text: string; after?: string }[] = [
  { id: "G-sinau", text: "Sinau" },
  { id: "G-basa", text: "basa" },
  { id: "G-Jawa", text: "Jawa", after: "," },
  { id: "G-gratis", text: "gratis" },
];

export function Tagline() {
  const { has, add, ready } = useReviews();
  const [shown, setShown] = useState<string | null>(null);

  const tap = (id: string) => {
    const it = getItem(id);
    playAudio(it?.a);
    add(id);
    setShown(id);
    track("home_word", { id });
  };

  return (
    <h1 lang="jv" className="jv flex flex-wrap items-baseline gap-x-[0.28em] gap-y-2 text-[clamp(3.2rem,13vw,8.5rem)] font-extrabold leading-[0.95] tracking-tight">
      {WORDS.map((w) => {
        const it = getItem(w.id);
        const kept = ready && has(w.id);
        return (
          <span key={w.id} className="inline-flex flex-col">
            <span className="flex items-baseline">
            <button
              type="button"
              onClick={() => tap(w.id)}
              aria-label={`${w.text}: ${it?.en ?? ""}. Play and add to review`}
              className={`rounded-lg text-left transition hover:text-accent focus-visible:text-accent ${kept ? "underline decoration-accent decoration-[0.06em] underline-offset-[0.12em]" : ""}`}
            >
              {w.text}
            </button>
            {w.after && <span aria-hidden="true">{w.after}</span>}
            </span>
            <span
              aria-live="polite"
              className={`mt-1 h-5 font-sans text-sm font-medium tracking-normal text-muted transition-opacity ${shown === w.id || kept ? "opacity-100" : "opacity-0"}`}
            >
              {it?.en}
            </span>
          </span>
        );
      })}
    </h1>
  );
}
