"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useReviews } from "@/lib/reviews";

const LINKS = [
  { href: "/lessons", label: "Lessons", match: (p: string) => p.startsWith("/lesson") || p.startsWith("/introduction") },
  { href: "/review", label: "Review", match: (p: string) => p.startsWith("/review") },
  { href: "/guide", label: "Guide", match: (p: string) => p.startsWith("/guide") },
  { href: "/account", label: "Account", match: (p: string) => p.startsWith("/account") },
];

export function Nav() {
  const path = usePathname();
  const { dueIds, ready, email } = useReviews();
  const due = ready ? dueIds.length : 0;

  const badge = due > 0 && (
    <span className="ml-1 rounded-full bg-accent px-1.5 text-xs font-semibold text-accent-fg" aria-label={`${due} due`}>
      {due}
    </span>
  );

  return (
    <>
      <header className="sticky top-0 z-20 border-b border-line bg-bg/90 backdrop-blur">
        <div className="mx-auto flex max-w-3xl items-center justify-between px-4 py-3">
          <Link href="/" className="font-display text-2xl font-extrabold tracking-tight text-fg">
            keminter
          </Link>
          <nav className="hidden gap-1 sm:flex" aria-label="Main">
            {LINKS.map((l) => (
              <Link
                key={l.href}
                href={l.href}
                aria-current={l.match(path) ? "page" : undefined}
                className={`rounded-lg px-3 py-1.5 text-sm font-medium ${
                  l.match(path) ? "text-fg underline decoration-accent decoration-2 underline-offset-8" : "text-muted hover:text-fg"
                }`}
              >
                {l.href === "/account" && email ? "Account ✓" : l.label}
                {l.href === "/review" && badge}
              </Link>
            ))}
          </nav>
        </div>
      </header>
      <nav
        aria-label="Main"
        className="fixed inset-x-0 bottom-0 z-20 grid grid-cols-4 border-t border-line bg-bg/95 pb-[env(safe-area-inset-bottom)] backdrop-blur sm:hidden"
      >
        {LINKS.map((l) => (
          <Link
            key={l.href}
            href={l.href}
            aria-current={l.match(path) ? "page" : undefined}
            className={`flex flex-col items-center py-2.5 text-xs font-medium ${l.match(path) ? "text-accent-strong" : "text-muted"}`}
          >
            <span>
              {l.label}
              {l.href === "/review" && badge}
            </span>
          </Link>
        ))}
      </nav>
    </>
  );
}
