import Link from "next/link";
import { Suspense } from "react";
import { notFound } from "next/navigation";
import type { Metadata } from "next";
import { getItem, getLesson, lessons, pad, type CultureNote, type Item, type Tip } from "@/lib/course";
import { ItemList } from "@/components/ItemRow";
import { ReadingText } from "@/components/ReadingText";
import { DialogueScene } from "@/components/DialogueScene";
import { CanDo } from "@/components/CanDo";
import { StepNav } from "@/components/StepNav";
import { Figure } from "@/components/Figure";

export function generateStaticParams() {
  return lessons.map((l) => ({ n: String(l.n) }));
}

export async function generateMetadata(props: PageProps<"/lesson/[n]">): Promise<Metadata> {
  const { n } = await props.params;
  const l = getLesson(Number(n));
  return { title: l ? `${pad(l.n)} ${l.title}` : "Lesson" };
}

function Section({ id, title, children, note }: { id: string; title: string; children: React.ReactNode; note?: string }) {
  return (
    <section id={id} className="scroll-mt-32">
      <h3 className="mb-1 font-display text-xl font-bold">{title}</h3>
      {note && <p className="mb-2 text-sm text-muted">{note}</p>}
      {children}
    </section>
  );
}

/** A lesson step: big numbered heading, then its content. */
function Step({ id, n, title, intro, children }: { id: string; n: number; title: string; intro: string; children: React.ReactNode }) {
  return (
    <section id={id} className="scroll-mt-28 space-y-10 pt-4">
      <header>
        <p className="font-display text-sm font-bold uppercase tracking-widest text-accent-strong">Step {n}</p>
        <h2 className="font-display text-4xl font-extrabold tracking-tight">{title}</h2>
        <p className="mt-1 max-w-prose text-muted">{intro}</p>
      </header>
      {children}
    </section>
  );
}

export default function LessonPage(props: PageProps<"/lesson/[n]">) {
  // Reading params happens inside Suspense so navigation can show the shell instantly.
  return (
    <Suspense fallback={<p className="text-muted">Loading lesson…</p>}>
      <LessonContent params={props.params} />
    </Suspense>
  );
}

async function LessonContent({ params }: { params: PageProps<"/lesson/[n]">["params"] }) {
  const { n } = await params;
  const lesson = getLesson(Number(n));
  if (!lesson) notFound();

  const words = lesson.items.filter((i) => i.k !== "s" && i.a);
  const sentences = lesson.items.filter((i) => i.k === "s" && i.a);
  const textOnly = lesson.items.filter((i) => !i.a);
  const hasReading = lesson.reading.jv.length > 0 || lesson.reading.en.length > 0;
  const prev = getLesson(lesson.n - 1);
  const next = getLesson(lesson.n + 1);

  const culture = lesson.culture ?? [];
  const steps = [
    lesson.dialogues.length > 0 && { id: "listen", label: "Listen" },
    (lesson.tips?.length ?? 0) > 0 && { id: "understand", label: "Understand" },
    { id: "practise", label: "Practise" },
  ].filter(Boolean) as { id: string; label: string }[];
  let stepNo = 0;

  return (
    <article className="space-y-14">
      <header className="space-y-6">
        <LessonNav prev={prev} next={next} top />
        <div>
          <p className="font-display text-sm font-bold text-accent-strong">Lesson {pad(lesson.n)}</p>
          <h1 className="font-display text-5xl font-extrabold leading-[1.02] tracking-tight">{lesson.title}</h1>
          <p lang="jv" className="jv mt-1 text-xl text-muted">{lesson.titleJv}</p>
          {lesson.intro && <p className="mt-5 max-w-prose leading-relaxed">{lesson.intro}</p>}
        </div>
        {lesson.goals.length > 0 && <CanDo lesson={lesson.n} goals={lesson.goals} title="By the end of this lesson you can…" />}
      </header>

      <StepNav steps={steps} />

      {lesson.dialogues.length > 0 && (
        <Step id="listen" n={++stepNo} title="Listen"
          intro="Play each scene first without reading too closely. Then tap single lines to hear them again.">
          {lesson.dialogues.map((d) => (
            <div key={d.id} className="space-y-12">
              <DialogueScene d={d} />
              {culture.filter((c) => c.after === d.id).map((c) => <CultureNoteBlock key={c.title} note={c} />)}
            </div>
          ))}
        </Step>
      )}

      {lesson.tips && lesson.tips.length > 0 && (
        <Step id="understand" n={++stepNo} title="Understand" intro="What you just heard, and why it works that way.">
          <div className="space-y-12">
            {lesson.tips.map((t) => <TipBlock key={t.title} tip={t} />)}
          </div>
        </Step>
      )}

      <Step id="practise" n={++stepNo} title="Practise" intro="Test yourself, then go through the words and sentences. Keep the ones you want with the bookmark.">
        <Link href={`/lesson/${lesson.n}/practice`}
          className="inline-flex items-center gap-2 rounded-full bg-accent px-6 py-3 font-bold text-accent-fg hover:brightness-110">
          Start the practice →
        </Link>
        {words.length > 0 && (
          <Section id="words" title="Words & phrases"><ItemList items={words} /></Section>
        )}
        {sentences.length > 0 && (
          <Section id="sentences" title="Sentences"><ItemList items={sentences} /></Section>
        )}
        {hasReading && (
          <Section id="reading" title="Reading">
            <ReadingText jv={lesson.reading.jv} en={lesson.reading.en} />
          </Section>
        )}
        {lesson.grammar.length > 0 && (
          <Section id="grammar" title="Grammar notes">
            <ul className="max-w-prose space-y-3 leading-relaxed">
              {lesson.grammar.map((g, i) => <li key={i}>{g}</li>)}
            </ul>
          </Section>
        )}
        {textOnly.length > 0 && (
          <Section id="vocabulary" title="More vocabulary" note="From the lesson's word list. These have no recording yet.">
            <ItemList items={textOnly} />
          </Section>
        )}
      </Step>

      {lesson.goals.length > 0 && (
        <section className="border-t border-line pt-8">
          <CanDo lesson={lesson.n} goals={lesson.goals} title="Can you now…" />
        </section>
      )}

      <div className="border-t border-line pt-6"><LessonNav prev={prev} next={next} /></div>
    </article>
  );
}

function CultureNoteBlock({ note }: { note: CultureNote }) {
  return (
    <aside className="grid gap-5 border-y border-line py-8 sm:grid-cols-[minmax(0,1fr)_14rem]">
      <div>
        <p className="font-display text-xs font-bold uppercase tracking-widest text-indigo">Good to know</p>
        <h3 className="mt-1 font-display text-2xl font-bold">{note.title}</h3>
        <p className="mt-2 max-w-prose leading-relaxed"><Rich text={note.body} /></p>
      </div>
      {note.image && <Figure pic={note.image} />}
    </aside>
  );
}

/** Renders *word* as a highlighted Javanese word; everything else as plain text. */
function Rich({ text }: { text: string }) {
  return (
    <>
      {text.split(/(\*[^*]+\*)/).map((part, i) =>
        part.startsWith("*") && part.endsWith("*") && part.length > 2
          ? <span key={i} lang="jv" className="jv">{part.slice(1, -1)}</span>
          : part,
      )}
    </>
  );
}

function TipBlock({ tip }: { tip: Tip }) {
  const examples = (tip.examples ?? [])
    .map((id) => getItem(id))
    .filter((it): it is Item & { lesson: number } => Boolean(it))
    .map(({ id, jv, en, k, a }) => ({ id, jv, en, k, a }));
  return (
    <div>
      <h3 className="font-display text-2xl font-bold">{tip.title}</h3>
      <p className="mt-2 max-w-prose text-[1.05rem] leading-relaxed"><Rich text={tip.body} /></p>
      {examples.length > 0 && <div className="mt-4"><ItemList items={examples} /></div>}
      {tip.link && (
        <Link href={tip.link.href} className="mt-3 inline-block text-sm font-semibold text-accent-strong hover:underline">
          {tip.link.label} →
        </Link>
      )}
    </div>
  );
}

type L = ReturnType<typeof getLesson>;

/** Previous / next lesson links; shown at the top and the bottom of each lesson. */
function LessonNav({ prev, next, top = false }: { prev: L; next: L; top?: boolean }) {
  return (
    <nav className="flex items-center justify-between gap-3 text-sm" aria-label={top ? "Lesson navigation" : "Lesson navigation (bottom)"}>
      {top ? (
        <Link href="/lessons" className="text-muted hover:text-fg">← All lessons</Link>
      ) : prev ? (
        <Link href={`/lesson/${prev.n}`} className="text-muted hover:text-fg">← {pad(prev.n)} {prev.title}</Link>
      ) : <span />}
      <div className="flex items-center gap-2">
        {next && (
          <Link href={`/lesson/${next.n}`}
            className="font-semibold text-accent-strong hover:underline">
            {top ? `Next: ${pad(next.n)}` : `${pad(next.n)} ${next.title}`} →
          </Link>
        )}
      </div>
    </nav>
  );
}
