"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { getItem, lessonLabel } from "@/lib/course";
import { playAudio } from "@/lib/audio";
import { useReviews } from "@/lib/reviews";
import { newCard, previewLabel, type Card, type Grade } from "@/lib/srs";
import { PlayIcon } from "@/components/ItemRow";

const GRADES: { g: Grade; label: string; key: string; cls: string }[] = [
  { g: "again", label: "Again", key: "1", cls: "border-bad text-bad" },
  { g: "hard", label: "Hard", key: "2", cls: "border-line text-fg" },
  { g: "good", label: "Good", key: "3", cls: "border-good text-good" },
  { g: "easy", label: "Easy", key: "4", cls: "border-indigo text-indigo" },
];

/** One card. Mounted with key={itemId}, so "answer shown" resets automatically for the next card. */
function ReviewCard({ itemId, card, onAnswer, onRemove }: {
  itemId: string; card: Card; onAnswer: (g: Grade) => void; onRemove: () => void;
}) {
  const item = getItem(itemId)!;
  const [shown, setShown] = useState(false);

  useEffect(() => {
    if (item.a) playAudio(item.a);
  }, [item.a]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (!shown && (e.key === " " || e.key === "Enter")) { e.preventDefault(); setShown(true); }
      else if (shown) {
        const hit = GRADES.find((x) => x.key === e.key);
        if (hit) onAnswer(hit.g);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [shown, onAnswer]);

  return (
    <>
      <div className="rounded-2xl border border-line bg-surface p-8 text-center">
        <p className="text-xs font-semibold text-muted">{lessonLabel(item.lesson)}</p>
        {item.a ? (
          <>
            <button type="button" onClick={() => playAudio(item.a)} aria-label="Play"
              className="mx-auto mt-3 flex h-16 w-16 items-center justify-center rounded-full bg-accent text-accent-fg">
              <span className="scale-150"><PlayIcon /></span>
            </button>
            {!shown && <p className="mt-3 text-muted">What does it mean?</p>}
          </>
        ) : (
          <>
            <p className="mt-3 font-display text-2xl font-semibold">{item.en}</p>
            {!shown && <p className="mt-2 text-muted">Say it in Javanese (Krama)</p>}
          </>
        )}
        {shown && (
          <div className="mt-5 border-t border-line pt-5">
            <p className="font-display text-3xl font-semibold">{item.jv}</p>
            {item.a && <p className="mt-1 text-lg text-muted">{item.en}</p>}
          </div>
        )}
      </div>

      {!shown ? (
        <button type="button" onClick={() => setShown(true)} className="w-full rounded-full bg-accent py-3 font-semibold text-accent-fg">
          Show answer
        </button>
      ) : (
        <div className="grid grid-cols-4 gap-2">
          {GRADES.map(({ g, label, cls, key }) => (
            <button key={g} type="button" onClick={() => onAnswer(g)}
              className={`rounded-xl border bg-surface py-2.5 text-sm font-semibold ${cls}`} title={`Shortcut: ${key}`}>
              {label}
              <span className="block text-xs font-normal text-muted">{previewLabel(card, g)}</span>
            </button>
          ))}
        </div>
      )}
      <div className="text-center">
        <button type="button" onClick={onRemove} className="text-xs text-muted underline-offset-2 hover:text-bad hover:underline">
          Remove this item from my review
        </button>
      </div>
    </>
  );
}

export function ReviewSession() {
  const { ready, dueIds, cards, grade, remove } = useReviews();
  // null = session not started: follow what is due. Once the learner answers, the queue is fixed for the session.
  const [queue, setQueue] = useState<string[] | null>(null);
  const [done, setDone] = useState(0);

  if (!ready) return <p className="text-muted">Loading your review…</p>;

  const current = queue ?? dueIds.filter((id) => getItem(id));
  const id = current[0];

  if (!id) {
    const total = Object.keys(cards).length;
    return (
      <div className="rounded-2xl border border-line bg-surface p-8 text-center">
        <p className="font-display text-3xl font-semibold">{done > 0 ? "Sampun! Done for today." : "Nothing to review right now"}</p>
        <p className="mt-2 text-muted">
          {total === 0
            ? "Add words and sentences from the lessons with + Review."
            : `You have ${total} items in your review. New ones come due over the next days.`}
        </p>
        <Link href="/lessons" className="mt-5 inline-block rounded-full bg-accent px-5 py-2.5 font-semibold text-accent-fg">Go to lessons</Link>
      </div>
    );
  }

  const answer = (g: Grade) => {
    grade(id, g);
    setDone((d) => d + 1);
    setQueue(g === "again" ? [...current.slice(1), id] : current.slice(1));
  };
  const drop = () => {
    remove(id);
    setQueue(current.slice(1));
  };

  return (
    <div className="space-y-5">
      <p className="text-sm text-muted">{current.length} left · {done} done</p>
      <ReviewCard key={`${id}-${done}`} itemId={id} card={cards[id] ?? newCard(id)} onAnswer={answer} onRemove={drop} />
    </div>
  );
}
