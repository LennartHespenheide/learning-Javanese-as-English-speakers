import Link from "next/link";
import type { Metadata } from "next";
import { introduction } from "@/lib/course";
import { IndonesiaMap } from "@/components/IndonesiaMap";
import { Figure } from "@/components/Figure";

export const metadata: Metadata = { title: "Indonesia, Java and Javanese" };

export default function IntroductionPage() {
  const s = introduction.sections;
  return (
    <article className="space-y-16">
      <header>
        <Link href="/lessons" className="text-sm text-muted hover:text-fg">← All lessons</Link>
        <p className="mt-6 font-display text-sm font-bold uppercase tracking-widest text-accent-strong">Start here</p>
        <h1 className="font-display text-5xl font-extrabold leading-[1.02] tracking-tight">Indonesia, Java and Javanese</h1>
        <p className="mt-4 max-w-prose text-lg text-muted">
          Before the first lesson: where Javanese is spoken, who speaks it, and how it fits into one of the most diverse
          countries in the world.
        </p>
      </header>

      {s.map((sec, n) => (
        <section key={sec.id} id={sec.id} className="scroll-mt-20 space-y-6">
          <h2 className="font-display text-3xl font-extrabold tracking-tight">{sec.title}</h2>
          {n === 0 && introduction.map && <IndonesiaMap map={introduction.map} />}
          {sec.facts && (
            <dl className="grid gap-x-8 gap-y-4 sm:grid-cols-2">
              {sec.facts.map(([k, v]) => (
                <div key={k} className="border-t border-line pt-2">
                  <dt className="text-xs font-bold uppercase tracking-wider text-muted">{k}</dt>
                  <dd className="mt-0.5 text-lg">{v}</dd>
                </div>
              ))}
            </dl>
          )}
          <div className="max-w-prose space-y-4 text-[1.05rem] leading-relaxed">
            {sec.paragraphs.map((p, i) => <p key={i}>{p}</p>)}
          </div>
          {sec.images && sec.images.length > 0 && (
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
              {sec.images.map((im) => <Figure key={im.src} pic={im} tile />)}
            </div>
          )}
        </section>
      ))}

      <footer className="space-y-6 border-t border-line pt-8">
        <Link href="/lesson/1" className="group block">
          <span className="font-display text-sm font-bold uppercase tracking-widest text-accent-strong">Next</span>
          <span className="block font-display text-4xl font-extrabold tracking-tight group-hover:text-accent-strong">Lesson 1: Greetings and Introductions →</span>
          <span className="mt-1 block text-muted">Greet someone politely at any time of day.</span>
        </Link>
        <p className="text-xs text-muted">Sources: {introduction.sources.join("; ")}. Figures as of {introduction.updated}.</p>
      </footer>
    </article>
  );
}
