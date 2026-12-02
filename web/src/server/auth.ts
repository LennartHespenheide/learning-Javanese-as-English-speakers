import "server-only";
import { createHash, randomBytes, randomUUID } from "node:crypto";
import { cookies } from "next/headers";
import { db } from "@/server/db";
import { sendSignInEmail } from "@/server/mailer";

/**
 * Passwordless sign-in by email link.
 *  - Login links: 32 random bytes, valid 15 minutes, single use. Only their SHA-256 hash is stored.
 *  - Sessions: 32 random bytes in an httpOnly, SameSite=Lax cookie, valid 30 days. Only the hash is stored.
 *  - The emailed link opens /account?token=…, where the user confirms with a button (POST). This keeps email
 *    scanners that pre-open links from using up the token.
 */

export const SESSION_COOKIE = "bj_session";
const LOGIN_TTL_MS = 15 * 60 * 1000;
const SESSION_TTL_MS = 30 * 24 * 60 * 60 * 1000;

const newToken = () => randomBytes(32).toString("base64url");
const hash = (t: string) => createHash("sha256").update(t).digest("hex");

export function normalizeEmail(raw: unknown): string | null {
  if (typeof raw !== "string") return null;
  const e = raw.trim().toLowerCase();
  if (e.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(e)) return null;
  return e;
}

// --- simple in-memory rate limit (per server process; use a shared store such as Redis when running several) ---
const hits = new Map<string, number[]>();
export function rateLimited(key: string, max: number, windowMs: number): boolean {
  const now = Date.now();
  const recent = (hits.get(key) ?? []).filter((t) => now - t < windowMs);
  recent.push(now);
  hits.set(key, recent);
  if (hits.size > 50_000) hits.clear(); // crude memory guard
  return recent.length > max;
}

export async function requestSignIn(email: string, origin: string) {
  const token = newToken();
  const d = await db();
  await d.run("DELETE FROM login_tokens WHERE expires_at < ?", [Date.now()]);
  await d.run("INSERT INTO login_tokens (token_hash, email, expires_at, used_at) VALUES (?, ?, ?, NULL)",
    [hash(token), email, Date.now() + LOGIN_TTL_MS]);
  await sendSignInEmail(email, `${origin}/account?token=${token}`);
}

/** Exchanges a login token for a session. Returns the session token, or null if invalid/expired/used. */
export async function completeSignIn(token: string): Promise<string | null> {
  if (!/^[A-Za-z0-9_-]{40,60}$/.test(token)) return null;
  const d = await db();
  return d.tx(async (t) => {
    const row = await t.get<{ email: string; expires_at: number; used_at: number | null }>(
      "SELECT email, expires_at, used_at FROM login_tokens WHERE token_hash = ?", [hash(token)]);
    if (!row || row.used_at || Number(row.expires_at) < Date.now()) return null;
    await t.run("UPDATE login_tokens SET used_at = ? WHERE token_hash = ?", [Date.now(), hash(token)]);
    let user = await t.get<{ id: string }>("SELECT id FROM users WHERE email = ?", [row.email]);
    if (!user) {
      user = { id: randomUUID() };
      await t.run("INSERT INTO users (id, email, created_at) VALUES (?, ?, ?)", [user.id, row.email, Date.now()]);
    }
    const session = newToken();
    await t.run("INSERT INTO sessions (token_hash, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)",
      [hash(session), user.id, Date.now() + SESSION_TTL_MS, Date.now()]);
    return session;
  });
}

export async function setSessionCookie(session: string) {
  (await cookies()).set(SESSION_COOKIE, session, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: SESSION_TTL_MS / 1000,
  });
}

export type SessionUser = { id: string; email: string };

export async function currentUser(): Promise<SessionUser | null> {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  if (!token || token.length > 100) return null;
  const d = await db();
  const row = await d.get<{ id: string; email: string; expires_at: number }>(
    `SELECT u.id, u.email, s.expires_at FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token_hash = ?`,
    [hash(token)]);
  if (!row || Number(row.expires_at) < Date.now()) return null;
  return { id: row.id, email: row.email };
}

export async function signOut() {
  const store = await cookies();
  const token = store.get(SESSION_COOKIE)?.value;
  if (token) await (await db()).run("DELETE FROM sessions WHERE token_hash = ?", [hash(token)]);
  store.delete(SESSION_COOKIE);
}
