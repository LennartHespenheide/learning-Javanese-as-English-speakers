import "server-only";

/**
 * Tiny database layer with two backends and one SQL dialect:
 *   - PostgreSQL when DATABASE_URL is set (production, scales with connection pooling)
 *   - SQLite via Node's built-in node:sqlite otherwise (local development, zero setup; file in .data/app.db)
 * Queries use "?" placeholders; they are converted to $1, $2, … for Postgres.
 * Only portable SQL is used (CREATE TABLE IF NOT EXISTS, INSERT … ON CONFLICT … DO UPDATE SET x = excluded.x).
 */

type Row = Record<string, unknown>;
export interface Db {
  all<T = Row>(sql: string, params?: unknown[]): Promise<T[]>;
  get<T = Row>(sql: string, params?: unknown[]): Promise<T | undefined>;
  run(sql: string, params?: unknown[]): Promise<void>;
  /** Run several statements atomically. */
  tx<T>(fn: (db: Db) => Promise<T>): Promise<T>;
}

const SCHEMA = [
  `CREATE TABLE IF NOT EXISTS users (
     id         TEXT PRIMARY KEY,
     email      TEXT NOT NULL UNIQUE,
     created_at BIGINT NOT NULL
   )`,
  `CREATE TABLE IF NOT EXISTS login_tokens (
     token_hash TEXT PRIMARY KEY,
     email      TEXT NOT NULL,
     expires_at BIGINT NOT NULL,
     used_at    BIGINT
   )`,
  `CREATE TABLE IF NOT EXISTS sessions (
     token_hash TEXT PRIMARY KEY,
     user_id    TEXT NOT NULL REFERENCES users (id) ON DELETE CASCADE,
     expires_at BIGINT NOT NULL,
     created_at BIGINT NOT NULL
   )`,
  `CREATE TABLE IF NOT EXISTS review_cards (
     user_id    TEXT NOT NULL REFERENCES users (id) ON DELETE CASCADE,
     item_id    TEXT NOT NULL,
     due_day    INTEGER NOT NULL,
     interval_days INTEGER NOT NULL,
     ease       DOUBLE PRECISION NOT NULL,
     reps       INTEGER NOT NULL,
     lapses     INTEGER NOT NULL,
     updated_at BIGINT NOT NULL,
     PRIMARY KEY (user_id, item_id)
   )`,
  `CREATE INDEX IF NOT EXISTS sessions_user ON sessions (user_id)`,
  `CREATE INDEX IF NOT EXISTS login_tokens_email ON login_tokens (email)`,
];

async function makePostgres(url: string): Promise<Db> {
  const { Pool } = await import("pg");
  const pool = new Pool({ connectionString: url, max: Number(process.env.DATABASE_POOL_MAX ?? 10) });
  const toPg = (sql: string) => {
    let i = 0;
    return sql.replace(/\?/g, () => `$${++i}`);
  };
  type Q = { query: (s: string, p?: unknown[]) => Promise<{ rows: Row[] }> };
  const wrap = (c: Q): Db => ({
    all: async <T,>(s: string, p: unknown[] = []) => (await c.query(toPg(s), p)).rows as T[],
    get: async <T,>(s: string, p: unknown[] = []) => (await c.query(toPg(s), p)).rows[0] as T | undefined,
    run: async (s: string, p: unknown[] = []) => { await c.query(toPg(s), p); },
    tx: async () => { throw new Error("nested transactions are not supported"); },
  });
  const db = wrap(pool);
  db.tx = async (fn) => {
    const client = await pool.connect();
    try {
      await client.query("BEGIN");
      const out = await fn(wrap(client));
      await client.query("COMMIT");
      return out;
    } catch (e) {
      await client.query("ROLLBACK");
      throw e;
    } finally {
      client.release();
    }
  };
  for (const s of SCHEMA) await db.run(s);
  return db;
}

async function makeSqlite(): Promise<Db> {
  const { DatabaseSync } = await import("node:sqlite");
  const { mkdirSync } = await import("node:fs");
  const path = await import("node:path");
  const dir = path.join(process.cwd(), ".data");
  mkdirSync(dir, { recursive: true });
  const sq = new DatabaseSync(path.join(dir, "app.db"));
  sq.exec("PRAGMA journal_mode = WAL; PRAGMA foreign_keys = ON;");
  type P = Parameters<ReturnType<typeof sq.prepare>["all"]>;
  const args = (p: unknown[]) => p as unknown as P;
  let queue: Promise<unknown> = Promise.resolve();
  const db: Db = {
    all: async <T,>(s: string, p: unknown[] = []) => sq.prepare(s).all(...args(p)) as T[],
    get: async <T,>(s: string, p: unknown[] = []) => sq.prepare(s).get(...args(p)) as T | undefined,
    run: async (s: string, p: unknown[] = []) => { sq.prepare(s).run(...args(p)); },
    // One connection: queue transactions so two requests never interleave inside BEGIN … COMMIT.
    tx: (fn) => {
      const run = queue.then(async () => {
        sq.exec("BEGIN");
        try {
          const out = await fn(db);
          sq.exec("COMMIT");
          return out;
        } catch (e) {
          sq.exec("ROLLBACK");
          throw e;
        }
      });
      queue = run.catch(() => undefined);
      return run;
    },
  };
  for (const s of SCHEMA) sq.exec(s);
  return db;
}

// One instance per server process (also survives dev hot reloads).
const g = globalThis as unknown as { __bjDb?: Promise<Db> };
export function db(): Promise<Db> {
  g.__bjDb ??= process.env.DATABASE_URL ? makePostgres(process.env.DATABASE_URL) : makeSqlite();
  return g.__bjDb;
}
