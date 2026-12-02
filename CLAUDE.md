# keminter: CLAUDE.md

keminter (formerly "Basa Jawa") is a free web app for English speakers learning polite Javanese (*krama*). It is built on
the public-domain 2007 *Javanese Familiarization Course (200 hrs)* (I Corps Foreign Language Training Center): 20 lessons,
about 1,100 items, about 950 original native recordings. Tagline: *Sinau basa Jawa, gratis*.

Read before working: `STATUS_SUMMARY.md` (current state), `HANDOFF.md` (full history and decisions),
`STYLE_GUIDE.md` (all learner-facing text), `README.md` (data pipeline), `web/README.md` (app and backend).

## Team: who does what

- **Claude**: builder. Implements tasks, writes code and content, runs the checks below.
- **Hermes** (the owner's agent): orchestrator. Sets tasks (GitHub issues), reviews and merges.
- **Lennart** (owner): decides direction, design and content. A native speaker reviews Javanese.

## Stack

| Part | What | Where |
|---|---|---|
| App | Next.js **16.4** (App Router, `cacheComponents`), React 19, Tailwind 4, TypeScript | `web/` |
| Backend | Own Node.js API routes; email-link sign-in, review sync | `web/src/app/api/`, `web/src/server/` |
| Database | SQLite via `node:sqlite` (`web/.data/app.db`) when `DATABASE_URL` is unset; PostgreSQL via `pg` when set. Same SQL | `web/src/server/db.ts` |
| Data pipeline | Python 3, **standard library only** | `scripts/` |
| Content | Extracted + curated JSON | `data/`, curated lessons in `data/lessons/Lnn.json` |
| Media | Original recordings (`media/audio/`), generated scene audio, photos, maps | `media/` |
| Voices | ElevenLabs (scene dialogues, a few single words), forced alignment for syllable timing | `scripts/dialogue_pilot.py`, `scripts/align_scenes.py` |
| Fonts | Bricolage Grotesque (display), Inter (body) via `next/font/google`, self-hosted at build | `web/src/app/layout.tsx` |

Generated, do not edit by hand: `web/src/data/course.json`, `web/public/audio/`, `web/public/images/`
(all written by `scripts/build_app.py`).

## Commands

App (run in `web/`, Node 22.13+ for `node:sqlite`; the owner's Mac uses Node 26):

```bash
npm install
npm run dev          # http://localhost:3000 (sign-in links are printed to the server log)
npm run build        # production build, all 20 lessons prerendered
npx tsc --noEmit     # type check
npm run lint
```

Build before `tsc`: `next build` generates the route types (`PageProps`, `LayoutProps`); without them `tsc` fails with TS2304.

Data pipeline (run from the repo root; always with `-I`; on the owner's Mac use `/usr/local/bin/python3`):

```bash
python3 -I scripts/build_app.py              # data/ + media/ -> web/src/data/course.json, web/public/audio, web/public/images
python3 -I scripts/build_dialogues.py        # -> data/dialogues.json
python3 -I scripts/align_scenes.py --lesson 1   # ElevenLabs forced alignment (needs key); cache: data/alignment.json
python3 -I scripts/tts_rules.py              # self-test: reproduces the 40 approved pilot inputs
python3 -I scripts/build_anki.py             # -> exports/ (git-ignored, deprioritised)
```

`scripts/extract.py` and `scripts/build_media.py` read the original 2007 course folder (`../Javanese - 200hr Course`),
which is **not in this repo**. Their output is already committed in `data/` and `media/`.

Environment: `web/.env.local.example` lists the app's settings (`DATABASE_URL`, `DATABASE_POOL_MAX`, `APP_URL`); none are
needed locally. Voice scripts read `ELEVENLABS_API_KEY` from a root `.env` (git-ignored).

**Done means:** `npm run build`, then `npx tsc --noEmit` and `npm run lint` pass in `web/`. After a pipeline change, rerun
`build_app.py` and commit its output together with the change.

## Hard rules

### Safety and git
1. **Never print, log or commit API keys or secrets.** Keys live only in `.env` files (git-ignored). Never add
   `web/.data/` (real sign-ins), `.env`, `node_modules/` or `.next/`.
2. **Never push to `main` directly.** One branch per task (`claude/<short-topic>`), open a PR that says what changed, how
   it was checked and what is still open. Hermes or Lennart merges.
3. **Ask before big direction changes** (new dependency, new service, schema change, design change, deleting content).
   Lennart likes short feedback rounds: confirm, then act.
4. **The 2007 source course is read-only.** Never modify it; fixes to source text go in `data/corrections.json`.

### Architecture
5. **Own Node.js backend. No Supabase, Firebase or other BaaS**, no per-user paid backend services.
6. **This is Next.js 16, not the Next.js you know.** Read `web/node_modules/next/dist/docs/` before using a Next API
   (async `params`, `PageProps<"/route">`, Suspense around params/`useSearchParams`, no `new Date()` during prerender).
   `web/AGENTS.md` is written by `next dev`; leave it.
7. **Python scripts use the standard library only** and run with `python3 -I`.
8. Server code stays in `web/src/server/` and never ships to the browser.

### Content and language
9. **Respell, never reword.** `data/spelling.json` changes spelling only (contemporary standard: *kula, punika, menapa,
   dhateng, badhe, griya, kaliyan*; names keep their *o*: Jono, Solo). The text must keep matching the recording. Wording
   changes wait for new audio or a native-speaker correction.
10. **IPA is internal only.** Never show IPA to learners; use plain-language pronunciation tips.
11. **All learner-facing text follows `STYLE_GUIDE.md`**: warm, plain, humble, no hype, no unprovable "only/first/best"
    claims, natural English translations, *Pak/Bu* kept as is.
12. **Never present an unconfirmed claim as certain.** Anything a native speaker must check goes in the lesson file's
    `review` list as a plain question.
13. **Credit sources.** Keep the public-domain course credit and licence credits (e.g. the Wikimedia map, CC BY-SA 3.0)
    on the pages that use them. Mark AI-generated audio as generated where the app does.
14. **Keep Lesson 19 ("The Military").** It will become a special lesson that is open about the course's military origin.
15. **Do not trim the original recordings**: many say the word twice (drill format).
16. After changing any dialogue line's text, **rerun `align_scenes.py`** for that lesson (the cache is keyed by audio path + text).

### Design
17. **No exoticism.** The design must not "represent Java" (no batik/wayang decoration). Functional, like any modern app.
18. Deep ocean-blue background (`#0a1d3c`), **orange only for actions and links**, no cards, no dashboard.
19. **Javanese text has one look everywhere**: CSS class `.jv`, display face, **never italic, never orange**.
20. **Practice never adds items to review automatically**; it only offers to add the missed ones. Review is a bookmark icon.
