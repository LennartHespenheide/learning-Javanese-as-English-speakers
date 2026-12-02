/** Small SM-2 style scheduler. Days are local calendar days, counted from 1970-01-01. */

export type Card = {
  itemId: string;
  dueDay: number;
  interval: number; // days
  ease: number;
  reps: number;
  lapses: number;
};

export type Grade = "again" | "hard" | "good" | "easy";

export function today(): number {
  const d = new Date();
  return Math.floor((d.getTime() - d.getTimezoneOffset() * 60000) / 86400000);
}

export function newCard(itemId: string): Card {
  return { itemId, dueDay: today(), interval: 0, ease: 2.5, reps: 0, lapses: 0 };
}

export function schedule(card: Card, grade: Grade): Card {
  let { interval, ease, reps, lapses } = card;
  switch (grade) {
    case "again":
      lapses += reps > 0 ? 1 : 0;
      interval = 0;
      ease = Math.max(1.3, ease - 0.2);
      break;
    case "hard":
      interval = Math.max(1, Math.round(interval * 1.2));
      ease = Math.max(1.3, ease - 0.15);
      break;
    case "good":
      interval = interval < 1 ? 1 : interval === 1 ? 3 : Math.round(interval * ease);
      break;
    case "easy":
      interval = interval < 1 ? 4 : Math.round(interval * ease * 1.3);
      ease += 0.15;
      break;
  }
  reps += 1;
  return { ...card, interval, ease, reps, lapses, dueDay: today() + interval };
}

/** Human label for the interval a grade would give, e.g. "3 d". */
export function previewLabel(card: Card, grade: Grade): string {
  const d = schedule(card, grade).interval;
  if (d === 0) return "now";
  if (d < 30) return `${d} d`;
  if (d < 365) return `${Math.round(d / 30)} mo`;
  return `${(d / 365).toFixed(1)} y`;
}
