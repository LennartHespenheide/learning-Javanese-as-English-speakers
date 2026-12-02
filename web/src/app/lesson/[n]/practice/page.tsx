import Link from "next/link";
import { Suspense } from "react";
import { notFound } from "next/navigation";
import type { Metadata } from "next";
import { getLesson, lessons, pad } from "@/lib/course";
import { Practice } from "@/components/Practice";

export function generateStaticParams() {
  return lessons.map((l) => ({ n: String(l.n) }));
}

export async function generateMetadata(props: PageProps<"/lesson/[n]/practice">): Promise<Metadata> {
  const { n } = await props.params;
  const l = getLesson(Number(n));
  return { title: l ? `Practice ${pad(l.n)}` : "Practice" };
}

export default function PracticePage(props: PageProps<"/lesson/[n]/practice">) {
  return (
    <Suspense fallback={<p className="text-muted">Loading practice…</p>}>
      <PracticeContent params={props.params} />
    </Suspense>
  );
}

async function PracticeContent({ params }: { params: PageProps<"/lesson/[n]/practice">["params"] }) {
  const { n } = await params;
  const lesson = getLesson(Number(n));
  if (!lesson) notFound();
  const items = lesson.items.filter((i) => i.a);
  const pool = lessons.flatMap((l) => l.items.filter((i) => i.a)).slice(0, 400);
  return (
    <div>
      <Link href={`/lesson/${lesson.n}`} className="text-sm text-muted hover:text-fg">← {lesson.title}</Link>
      <h1 className="mb-6 mt-3 font-display text-3xl font-semibold">Practice · Lesson {pad(lesson.n)}</h1>
      <Practice lessonN={lesson.n} items={items.length >= 4 ? items : lesson.items} pool={pool} />
    </div>
  );
}
