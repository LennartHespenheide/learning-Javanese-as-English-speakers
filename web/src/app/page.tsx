import Link from "next/link";
import { Tagline } from "@/components/Tagline";

export default function Home() {
  return (
    <div className="flex min-h-[70vh] flex-col justify-center gap-10">
      <Tagline />
      <div className="space-y-3 text-sm text-muted">
        <p>Tap a word to hear it. It goes straight into your review.</p>
        <Link href="/introduction" className="inline-block font-semibold text-accent-strong hover:underline">
          Start the course →
        </Link>
      </div>
    </div>
  );
}
