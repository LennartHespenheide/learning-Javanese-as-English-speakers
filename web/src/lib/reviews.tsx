"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { newCard, schedule, today, type Card, type Grade } from "@/lib/srs";
import { track } from "@/lib/analytics";

/**
 * Review cards, shared by the whole app.
 *  - Guests: stored in this browser (localStorage).
 *  - Signed in: stored on our server (/api/reviews); guest cards are moved into the account on first load.
 * Changes are applied instantly in the UI and saved in the background.
 */

const LOCAL_KEY = "basa-jawa:reviews:v1";

function readLocal(): Record<string, Card> {
  try {
    return JSON.parse(localStorage.getItem(LOCAL_KEY) || "{}");
  } catch {
    return {};
  }
}
function writeLocal(cards: Record<string, Card>) {
  try {
    localStorage.setItem(LOCAL_KEY, JSON.stringify(cards));
  } catch {
    /* storage blocked: keep working in memory */
  }
}
function clearLocal() {
  try {
    localStorage.removeItem(LOCAL_KEY);
  } catch {}
}

async function api(path: string, init?: RequestInit) {
  const res = await fetch(path, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    credentials: "same-origin",
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error((data as { error?: string }).error || `HTTP ${res.status}`);
  return data;
}

type ReviewContext = {
  ready: boolean;
  cards: Record<string, Card>;
  has: (itemId: string) => boolean;
  toggle: (itemId: string) => void;
  add: (itemId: string) => void;
  remove: (itemId: string) => void;
  grade: (itemId: string, g: Grade) => void;
  dueIds: string[];
  email: string | null;
  accountsEnabled: boolean;
  signOut: () => Promise<void>;
  /** Re-check who is signed in (after confirming a sign-in link). */
  refresh: () => Promise<void>;
  syncError: string | null;
};

const Ctx = createContext<ReviewContext | null>(null);

export function ReviewProvider({ children }: { children: React.ReactNode }) {
  const [cards, setCards] = useState<Record<string, Card>>({});
  const [ready, setReady] = useState(false);
  const [email, setEmail] = useState<string | null>(null);
  const [syncError, setSyncError] = useState<string | null>(null);
  const signedIn = useRef(false);
  const cardsRef = useRef(cards);

  /** Update state and the ref together, so callbacks always see the latest cards. */
  const commit = useCallback((next: Record<string, Card>) => {
    cardsRef.current = next;
    setCards(next);
  }, []);

  const load = useCallback(async () => {
    try {
      const me = (await api("/api/me")) as { email: string | null };
      if (!me.email) {
        signedIn.current = false;
        setEmail(null);
        commit(readLocal());
        return;
      }
      const { cards: list } = (await api("/api/reviews")) as { cards: Card[] };
      const server: Record<string, Card> = {};
      for (const c of list) server[c.itemId] = c;
      // Move cards collected as a guest into the account (the account wins on conflicts).
      const toUpload = Object.values(readLocal()).filter((c) => !server[c.itemId]);
      for (let i = 0; i < toUpload.length; i += 500) {
        await api("/api/reviews", { method: "PUT", body: JSON.stringify({ cards: toUpload.slice(i, i + 500) }) });
      }
      for (const c of toUpload) server[c.itemId] = c;
      if (toUpload.length) track("guest_cards_merged", { count: toUpload.length });
      clearLocal();
      signedIn.current = true;
      setEmail(me.email);
      commit(server);
      setSyncError(null);
    } catch (e) {
      // Server unreachable: keep working as a guest.
      setSyncError(e instanceof Error ? e.message : "sync failed");
      commit(readLocal());
    } finally {
      setReady(true);
    }
  }, [commit]);

  useEffect(() => {
    // Load once the component is mounted (browser only).
    Promise.resolve().then(load);
  }, [load]);

  const persist = useCallback((next: Record<string, Card>, changed: Card | null, removedId?: string) => {
    if (!signedIn.current) {
      writeLocal(next);
      return;
    }
    const req = removedId
      ? api("/api/reviews", { method: "DELETE", body: JSON.stringify({ itemId: removedId }) })
      : api("/api/reviews", { method: "PUT", body: JSON.stringify({ cards: [changed] }) });
    req.then(() => setSyncError(null), (e: Error) => setSyncError(e.message));
  }, []);

  const add = useCallback((itemId: string) => {
    if (cardsRef.current[itemId]) return;
    const c = newCard(itemId);
    const next = { ...cardsRef.current, [itemId]: c };
    commit(next);
    persist(next, c);
    track("review_add", { itemId });
  }, [persist, commit]);

  const remove = useCallback((itemId: string) => {
    if (!cardsRef.current[itemId]) return;
    const next = { ...cardsRef.current };
    delete next[itemId];
    commit(next);
    persist(next, null, itemId);
    track("review_remove", { itemId });
  }, [persist, commit]);

  const toggle = useCallback((itemId: string) => {
    if (cardsRef.current[itemId]) remove(itemId);
    else add(itemId);
  }, [add, remove]);

  const grade = useCallback((itemId: string, g: Grade) => {
    const cur = cardsRef.current[itemId] ?? newCard(itemId);
    const c = schedule(cur, g);
    const next = { ...cardsRef.current, [itemId]: c };
    commit(next);
    persist(next, c);
    track("review_grade", { grade: g });
  }, [persist, commit]);

  const signOut = useCallback(async () => {
    await api("/api/auth/logout", { method: "POST", body: "{}" }).catch(() => undefined);
    signedIn.current = false;
    setEmail(null);
    commit({});
    track("sign_out");
  }, [commit]);

  const value = useMemo<ReviewContext>(() => {
    // Only in the browser after loading: "today" must never be frozen into the prerendered page.
    const t = ready ? today() : 0;
    const dueIds = ready
      ? Object.values(cards).filter((c) => c.dueDay <= t).sort((a, b) => a.dueDay - b.dueDay).map((c) => c.itemId)
      : [];
    return {
      ready, cards, dueIds, email, accountsEnabled: true, syncError,
      has: (id) => Boolean(cards[id]), add, remove, toggle, grade, signOut, refresh: load,
    };
  }, [ready, cards, email, syncError, add, remove, toggle, grade, signOut, load]);

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useReviews() {
  const v = useContext(Ctx);
  if (!v) throw new Error("useReviews must be used inside <ReviewProvider>");
  return v;
}
