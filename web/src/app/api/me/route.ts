import { currentUser } from "@/server/auth";

/** Who is signed in (email only), or null for guests. */
export async function GET() {
  const user = await currentUser();
  return Response.json({ email: user?.email ?? null }, { headers: { "Cache-Control": "no-store" } });
}
