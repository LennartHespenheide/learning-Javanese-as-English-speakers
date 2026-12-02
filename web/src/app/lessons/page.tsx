import Link from "next/link";
import type { Metadata } from "next";
import { lessons, pad } from "@/lib/course";

export const metadata: Metadata = { title: "Lessons" };

function Row({ href, num, title, titleJv }: { href: string; num: string; title: string; titleJv: string }) {
  return (
    <li>
      <Link href={href} className="group grid grid-cols-[3rem_minmax(0,1fr)_auto] items-baseline gap-x-3 border-b border-line py-4">
        <span className="font-display text-sm font-semibold tabular-nums text-muted">{num}</span>
        <span className="min-w-0">
          <span className="block font-display text-xl font-bold leading-snug group-hover:text-accent-strong">{title}</span>
          {titleJv && <span lang="jv" className="jv block text-base font-medium text-muted">{titleJv}</span>}
        </span>
        <span aria-hidden="true" className="text-muted transition group-hover:translate-x-1 group-hover:text-accent-strong">→</span>
      </Link>
    </li>
  );
}

export default function LessonsPage() {
  return (
    <div>
      <h1 className="font-display text-4xl font-extrabold tracking-tight">Lessons</h1>
      <ol className="mt-6 border-t border-line">
        <Row href="/introduction" num="00" title="Indonesia, Java and Javanese" titleJv="" />
        {lessons.map((l) => (
          <Row key={l.n} href={`/lesson/${l.n}`} num={pad(l.n)} title={l.title} titleJv={l.titleJv} />
        ))}
      </ol>
    </div>
  );
}
