import { normalizeEmail, rateLimited, requestSignIn } from "@/server/auth";
import { MailNotConfigured } from "@/server/mailer";
import { clientIp, fail, readJson, sameOrigin, siteOrigin } from "@/server/http";

/** POST { email } -> sends a sign-in link. Always answers the same way, so it doesn't reveal who has an account. */
export async function POST(req: Request) {
  if (!sameOrigin(req)) return fail(403, "forbidden");
  let body: unknown;
  try { body = await readJson(req, 2_000); } catch { return fail(400, "invalid request"); }
  const email = normalizeEmail((body as { email?: unknown })?.email);
  if (!email) return fail(400, "Please enter a valid email address.");

  if (rateLimited(`ip:${clientIp(req)}`, 10, 15 * 60_000) || rateLimited(`email:${email}`, 3, 15 * 60_000)) {
    return fail(429, "Too many requests. Please wait a few minutes and try again.");
  }
  try {
    await requestSignIn(email, siteOrigin(req));
  } catch (e) {
    if (e instanceof MailNotConfigured) return fail(503, "Sign-in by email is not available yet.");
    throw e;
  }
  return Response.json({ ok: true });
}
