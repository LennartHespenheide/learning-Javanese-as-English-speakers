"use client";

import { useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { useReviews } from "@/lib/reviews";
import { track } from "@/lib/analytics";

async function post(path: string, body: unknown) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "same-origin",
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error((data as { error?: string }).error || "Something went wrong.");
}

/** Shown when the user arrives from the emailed link (/account?token=…). */
function ConfirmSignIn({ token }: { token: string }) {
  const { refresh } = useReviews();
  const router = useRouter();
  const [state, setState] = useState<"idle" | "busy" | "error">("idle");
  const [error, setError] = useState("");
  const confirm = async () => {
    setState("busy");
    try {
      await post("/api/auth/verify", { token });
      track("sign_in");
      await refresh();
      router.replace("/account");
    } catch (e) {
      setState("error");
      setError(e instanceof Error ? e.message : "Sign-in failed.");
    }
  };
  return (
    <div className="rounded-2xl border border-line bg-surface p-6">
      <h2 className="font-display text-xl font-semibold">Finish signing in</h2>
      <p className="mt-2 text-muted">Press the button to sign in on this device.</p>
      <button type="button" onClick={confirm} disabled={state === "busy"}
        className="mt-4 rounded-full bg-accent px-5 py-2.5 font-semibold text-accent-fg hover:bg-accent-strong disabled:opacity-60">
        {state === "busy" ? "Signing in…" : "Sign in"}
      </button>
      {state === "error" && <p className="mt-3 text-sm text-bad">{error}</p>}
    </div>
  );
}

export function AccountPanel() {
  const { ready, email, signOut, cards, syncError } = useReviews();
  const params = useSearchParams();
  const token = params.get("token");
  const [input, setInput] = useState("");
  const [status, setStatus] = useState<"idle" | "sending" | "sent" | "error">("idle");
  const [error, setError] = useState("");
  const count = Object.keys(cards).length;

  if (!ready) return <p className="text-muted">Loading…</p>;
  if (token && !email) return <ConfirmSignIn token={token} />;

  if (email) {
    return (
      <div className="space-y-4 rounded-2xl border border-line bg-surface p-6">
        <p className="text-sm text-muted">Signed in as</p>
        <p className="text-lg font-semibold">{email}</p>
        <p className="text-muted">{count} items in your review, saved to your account and available on all your devices.</p>
        {syncError && <p className="text-sm text-bad">Sync problem: {syncError}</p>}
        <button type="button" onClick={() => signOut()}
          className="rounded-full border border-line px-5 py-2.5 font-semibold hover:border-bad hover:text-bad">
          Sign out
        </button>
      </div>
    );
  }

  const send = async (e: React.FormEvent) => {
    e.preventDefault();
    setStatus("sending");
    try {
      await post("/api/auth/request", { email: input });
      setStatus("sent");
      track("sign_in_link_sent");
    } catch (err) {
      setStatus("error");
      setError(err instanceof Error ? err.message : "Something went wrong.");
    }
  };

  return (
    <div className="rounded-2xl border border-line bg-surface p-6">
      <h2 className="font-display text-xl font-semibold">Sign in or create an account</h2>
      <p className="mt-2 text-muted">
        We email you a sign-in link, no password needed. Your review is then saved to your account and available on all
        your devices.{count > 0 && ` The ${count} items you collected as a guest move into your account.`}
      </p>
      {status === "sent" ? (
        <p className="mt-4 rounded-xl bg-accent-soft p-4">
          Check your inbox for the sign-in link. It is valid for 15 minutes.
          {process.env.NODE_ENV !== "production" && (
            <span className="mt-1 block text-sm text-muted">Development: the link is printed in the server log.</span>
          )}
        </p>
      ) : (
        <form onSubmit={send} className="mt-4 flex flex-col gap-2 sm:flex-row">
          <label htmlFor="email" className="sr-only">Email</label>
          <input id="email" type="email" required autoComplete="email" value={input}
            onChange={(e) => setInput(e.target.value)} placeholder="you@example.com"
            className="flex-1 rounded-full border border-line bg-bg px-4 py-2.5" />
          <button type="submit" disabled={status === "sending"}
            className="rounded-full bg-accent px-5 py-2.5 font-semibold text-accent-fg hover:bg-accent-strong disabled:opacity-60">
            {status === "sending" ? "Sending…" : "Email me a link"}
          </button>
        </form>
      )}
      {status === "error" && <p className="mt-2 text-sm text-bad">{error}</p>}
    </div>
  );
}
