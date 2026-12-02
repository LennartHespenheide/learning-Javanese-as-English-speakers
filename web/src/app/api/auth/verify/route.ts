import { completeSignIn, rateLimited, setSessionCookie } from "@/server/auth";
import { clientIp, fail, readJson, sameOrigin } from "@/server/http";

/** POST { token } -> exchanges a one-time sign-in token for a session cookie. */
export async function POST(req: Request) {
  if (!sameOrigin(req)) return fail(403, "forbidden");
  if (rateLimited(`verify:${clientIp(req)}`, 20, 15 * 60_000)) return fail(429, "Too many attempts.");
  let body: unknown;
  try { body = await readJson(req, 1_000); } catch { return fail(400, "invalid request"); }
  const token = (body as { token?: unknown })?.token;
  const session = typeof token === "string" ? await completeSignIn(token) : null;
  if (!session) return fail(400, "This sign-in link is invalid or has expired. Please request a new one.");
  await setSessionCookie(session);
  return Response.json({ ok: true });
}
