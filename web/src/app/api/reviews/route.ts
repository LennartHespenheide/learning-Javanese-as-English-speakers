import { currentUser } from "@/server/auth";
import { db } from "@/server/db";
import { fail, readJson, sameOrigin } from "@/server/http";

/**
 * Review cards of the signed-in user.
 *   GET                      -> { cards: Card[] }
 *   PUT    { cards: Card[] } -> upsert (one card when grading, many when merging guest cards)
 *   DELETE { itemId }        -> remove one card
 */

type Card = { itemId: string; dueDay: number; interval: number; ease: number; reps: number; lapses: number };
type Row = { item_id: string; due_day: number; interval_days: number; ease: number; reps: number; lapses: number };

const MAX_BATCH = 500;
const MAX_CARDS_PER_USER = 20_000;
const ITEM_ID = /^[A-Za-z0-9-]{1,40}$/;
const int = (v: unknown, min: number, max: number) => Number.isInteger(v) && (v as number) >= min && (v as number) <= max;

function validCard(c: unknown): c is Card {
  const x = c as Card;
  return Boolean(x) && typeof x.itemId === "string" && ITEM_ID.test(x.itemId)
    && int(x.dueDay, 0, 200_000) && int(x.interval, 0, 36_500)
    && typeof x.ease === "number" && Number.isFinite(x.ease) && x.ease >= 1 && x.ease <= 5
    && int(x.reps, 0, 100_000) && int(x.lapses, 0, 100_000);
}

const noStore = { "Cache-Control": "no-store" };

export async function GET() {
  const user = await currentUser();
  if (!user) return fail(401, "not signed in");
  const rows = await (await db()).all<Row>(
    "SELECT item_id, due_day, interval_days, ease, reps, lapses FROM review_cards WHERE user_id = ?", [user.id]);
  const cards: Card[] = rows.map((r) => ({
    itemId: r.item_id, dueDay: Number(r.due_day), interval: Number(r.interval_days), ease: Number(r.ease),
    reps: Number(r.reps), lapses: Number(r.lapses),
  }));
  return Response.json({ cards }, { headers: noStore });
}

export async function PUT(req: Request) {
  if (!sameOrigin(req)) return fail(403, "forbidden");
  const user = await currentUser();
  if (!user) return fail(401, "not signed in");
  let body: unknown;
  try { body = await readJson(req); } catch { return fail(400, "invalid request"); }
  const cards = (body as { cards?: unknown })?.cards;
  if (!Array.isArray(cards) || cards.length === 0 || cards.length > MAX_BATCH || !cards.every(validCard)) {
    return fail(400, "invalid cards");
  }
  const d = await db();
  const count = await d.get<{ n: number }>("SELECT COUNT(*) AS n FROM review_cards WHERE user_id = ?", [user.id]);
  if (Number(count?.n ?? 0) + cards.length > MAX_CARDS_PER_USER) return fail(413, "review limit reached");
  const now = Date.now();
  await d.tx(async (t) => {
    for (const c of cards) {
      await t.run(
        `INSERT INTO review_cards (user_id, item_id, due_day, interval_days, ease, reps, lapses, updated_at)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?)
         ON CONFLICT (user_id, item_id) DO UPDATE SET
           due_day = excluded.due_day, interval_days = excluded.interval_days, ease = excluded.ease,
           reps = excluded.reps, lapses = excluded.lapses, updated_at = excluded.updated_at`,
        [user.id, c.itemId, c.dueDay, c.interval, c.ease, c.reps, c.lapses, now]);
    }
  });
  return Response.json({ ok: true, saved: cards.length });
}

export async function DELETE(req: Request) {
  if (!sameOrigin(req)) return fail(403, "forbidden");
  const user = await currentUser();
  if (!user) return fail(401, "not signed in");
  let body: unknown;
  try { body = await readJson(req, 1_000); } catch { return fail(400, "invalid request"); }
  const itemId = (body as { itemId?: unknown })?.itemId;
  if (typeof itemId !== "string" || !ITEM_ID.test(itemId)) return fail(400, "invalid item");
  await (await db()).run("DELETE FROM review_cards WHERE user_id = ? AND item_id = ?", [user.id, itemId]);
  return Response.json({ ok: true });
}
