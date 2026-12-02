import { signOut } from "@/server/auth";
import { fail, sameOrigin } from "@/server/http";

export async function POST(req: Request) {
  if (!sameOrigin(req)) return fail(403, "forbidden");
  await signOut();
  return Response.json({ ok: true });
}
