import { Suspense } from "react";
import type { Metadata } from "next";
import { AccountPanel } from "@/components/AccountPanel";

export const metadata: Metadata = { title: "Account" };

export default function AccountPage() {
  return (
    <div>
      <h1 className="mb-6 font-display text-3xl font-semibold">Account</h1>
      {/* AccountPanel reads ?token= from the URL, which is only known in the browser. */}
      <Suspense fallback={<p className="text-muted">Loading…</p>}>
        <AccountPanel />
      </Suspense>
    </div>
  );
}
