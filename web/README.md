# Basa Jawa (web app)

Learn polite Javanese (Krama) with the original native recordings of the 2007 course.
Next.js 16 (App Router, Cache Components) + Tailwind 4, with its own Node.js backend (API routes) for accounts
and synced reviews. No third-party backend service.

## Run

```bash
npm install
npm run dev        # http://localhost:3000
npm run build      # production build (all 20 lessons prerendered)
```

Content comes from the parent project: `python3 -I ../scripts/build_app.py` rebuilds `src/data/course.json`
and copies the referenced recordings to `public/audio/`.

## Features

- **Introduction**: Indonesia, Java, languages, diversity and etiquette (`../data/introduction.json`, rewritten from
  the 2007 course introduction with current figures).
- **Scenes**: 19 course dialogues rebuilt from the flattened 2007 tables (`../scripts/build_dialogues.py`), with a
  short setting, speaker names, play-all and per-line review (`../data/dialogue_scenes.json`; English marked as
  original, corrected or added; needs native review).

- **Lessons**: words & phrases, sentences, reading text, grammar notes, extra vocabulary. Tap to hear native audio.
- **Add to review**: every row has "+ Review" (on hover on desktop, always visible on touch). In reading texts, course
  words are underlined on hover with their meaning; click to add. Common Krama words come from a small added
  glossary (`../data/glossary_core.json`, not in the 2007 course, needs native check).
- **Practice**: 10 questions per lesson (listen / read / recall). Adds nothing automatically; offers to add misses.
- **Review**: spaced repetition (SM-2 style, `src/lib/srs.ts`), audio first, Again/Hard/Good/Easy, keys 1–4.
- **Accounts**: passwordless email sign-in (own backend). Guests keep reviews in the browser; on sign-in they move to the account.
- **Analytics**: `src/lib/analytics.ts` is a no-op hook (provider not chosen yet). Events: review_add/remove/grade,
  practice_start, sign-in.
- **Fonts**: Inter + Fraunces via `next/font/google`, downloaded at build time and served from this site
  (browsers never contact Google).

## Backend

API routes in `src/app/api/`, server code in `src/server/` (never shipped to the browser).

| Route | Purpose |
|---|---|
| `GET /api/me` | signed-in email or null |
| `POST /api/auth/request` | `{email}` → emails a one-time sign-in link (15 min) |
| `POST /api/auth/verify` | `{token}` → sets the session cookie (30 days) |
| `POST /api/auth/logout` | ends the session |
| `GET/PUT/DELETE /api/reviews` | the user's review cards (PUT upserts up to 500 at once) |

- **Database** (`src/server/db.ts`): SQLite (Node's built-in `node:sqlite`, file `.data/app.db`) when `DATABASE_URL`
  is unset; PostgreSQL when it is set. Same SQL for both; tables are created on start.
- **Security**: login links and sessions are stored only as SHA-256 hashes; session cookie is httpOnly + SameSite=Lax
  (+ Secure in production); state-changing requests must come from this origin; strict input validation; rate limits
  on sign-in (in memory per process, use a shared store such as Redis when running several servers).
- **Email** (`src/server/mailer.ts`): not connected yet. In development the sign-in link is printed in the server log;
  in production sign-in returns "not available" until a provider (Postmark, SES, Resend, SMTP…) is added there.
- **Config**: see `.env.local.example` (`DATABASE_URL`, `DATABASE_POOL_MAX`, `APP_URL`).

Tested locally with SQLite (sign-in, one-time links, review CRUD, guest merge, origin check, validation).
The PostgreSQL path is written but not yet tested against a real database.

## Before launch

- Privacy policy + imprint (accounts store email addresses; analytics may need a consent banner).
- Native-speaker review of English glosses and the added core glossary.
