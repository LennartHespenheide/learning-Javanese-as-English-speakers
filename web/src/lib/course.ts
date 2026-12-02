import raw from "@/data/course.json";

/** k: w = word, p = phrase, s = sentence. a: audio id (file in /public/audio) or null. */
export type Item = { id: string; jv: string; en: string; k: "w" | "p" | "s"; a: string | null };
/** sy: syllables with times in ms ([text, start, end]); joined they give jv exactly. Only where the audio was aligned. */
export type DialogueLine = { s: string | null; jv: string; en: string | null; a: string; id: string | null; note: string | null; sy?: [string, number, number][] };
/** An image shown with a scene or a culture note. placeholder: a stand-in from the 2007 course until the final illustration exists. */
export type Picture = { src: string; alt: string; caption?: string; credit?: string; placeholder?: boolean };
/** A short culture note placed between scenes (after the scene with id "after"). */
export type CultureNote = { after: string; title: string; body: string; image?: Picture };
export type Dialogue = {
  id: string;
  title: string;
  setting: string;
  /** Where the English comes from: original 2007 course, corrected, or added for the app (unreviewed). */
  translation: "original" | "corrected" | "added";
  lines: DialogueLine[];
  image?: Picture;
  /** "generated": AI voices, one clip per line, cut so they play back to back. Absent: the original 2007 recordings. */
  voices?: "generated";
};
export type IntroSection = { id: string; title: string; facts?: [string, string][]; paragraphs: string[]; images?: Picture[] };
export type MapLabel = { text: string; x: number; y: number; java: boolean; arrow?: "up" | "down" };
export type Introduction = {
  updated: string; sections: IntroSection[]; sources: string[];
  map?: { src: string; alt: string; credit: string; creditUrl: string; labels: MapLabel[] };
};

/** A curated "how it works" tip: body uses *asterisks* for Javanese words; examples are item or dialogue-line ids. */
export type Tip = { title: string; body: string; examples?: string[]; link?: { href: string; label: string } };

export type Lesson = {
  n: number;
  title: string;
  titleJv: string;
  /** Short curated introduction (lessons rewritten for the app). */
  intro?: string;
  goals: string[];
  tips?: Tip[];
  culture?: CultureNote[];
  reading: { jv: string[]; en: string[] };
  grammar: string[];
  items: Item[];
  dialogues: Dialogue[];
};

type Course = {
  version: number; title: string; source: string; lessons: Lesson[]; glossary: Item[]; introduction: Introduction;
};
const course = raw as Course;

export const lessons: Lesson[] = course.lessons;
export const courseSource = course.source;
/** Core words added to the course (lesson 0) so reading texts get clean glosses. */
export const glossary: Item[] = course.glossary ?? [];
export const introduction: Introduction = course.introduction;

export function getLesson(n: number): Lesson | undefined {
  return lessons.find((l) => l.n === n);
}

const byId = new Map<string, Item & { lesson: number }>();
for (const l of lessons) for (const it of l.items) byId.set(it.id, { ...it, lesson: l.n });
for (const it of glossary) byId.set(it.id, { ...it, lesson: 0 });
// Dialogue lines can be added to review too.
for (const l of lessons)
  for (const d of l.dialogues)
    for (const ln of d.lines)
      if (ln.id && !byId.has(ln.id))
        byId.set(ln.id, { id: ln.id, jv: ln.jv, en: ln.en ?? "", k: "s", a: ln.a, lesson: l.n });

/** "Lesson 03", or "Core words" for the added glossary. */
export function lessonLabel(n: number) {
  return n === 0 ? "Core words" : `Lesson ${String(n).padStart(2, "0")}`;
}

export function getItem(id: string) {
  return byId.get(id);
}

/** Lowercase lookup of single course words, used to make words in reading texts clickable. */
export function normalizeWord(w: string) {
  return w.toLowerCase().replace(/[^a-zà-ÿ-]/g, "");
}

/** Prefer dictionary-like glosses ("big") over whole answers ("Yes, he does."). Lower is better. */
function glossCost(en: string) {
  const words = en.trim().split(/\s+/).length;
  const sentenceLike = /[.?!,]\s*$|^(yes|no)\b/i.test(en.trim()) ? 10 : 0;
  return sentenceLike + words;
}

export function buildWordIndex(): Record<string, string> {
  const best: Record<string, { id: string; cost: number }> = {};
  for (const it of glossary) best[normalizeWord(it.jv)] = { id: it.id, cost: -1 }; // curated glosses win
  for (const l of lessons)
    for (const it of l.items) {
      const clean = it.jv.replace(/\(.*?\)/g, "").trim().replace(/[.!?]$/, "");
      if (clean.includes(" ") || clean.length < 2) continue;
      const k = normalizeWord(clean);
      if (!k) continue;
      const cost = glossCost(it.en);
      if (!best[k] || cost < best[k].cost) best[k] = { id: it.id, cost };
    }
  return Object.fromEntries(Object.entries(best).map(([k, v]) => [k, v.id]));
}

export function lessonHref(n: number) {
  return `/lesson/${n}`;
}

export function pad(n: number) {
  return String(n).padStart(2, "0");
}
