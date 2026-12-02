# Handoff: Javanese course modernisation (as of 2026-11-27)

Read this first in a new session. Details live in `README.md` (data pipeline) and `web/README.md` (app).

## Goal

Turn the 2007 US military *Javanese Familiarization Course (200 hrs)* (`../Javanese - 200hr Course/`, read-only,
Word-exported HTML + MP3s) into a modern language-learning **web app** with native audio, scenes/dialogues,
click-to-add spaced review, accounts and a clean design. Target: English speakers learning polite Javanese (Krama);
Android matters (Indonesian users), so web first, possibly wrapped as store apps later.

## User preferences and decisions (keep these)

- Talks in short feedback rounds; likes being asked before big direction changes; changes mind quickly. Confirm, then act.
- **Web app** (Next.js), not native iOS. **Own Node.js backend, no Supabase/BaaS** (expects fast-growing user base, wants no
  per-user backend costs). Accounts, server, analytics and Google Fonts are all wanted.
- **Name**: the app is **keminter** (renamed from "Basa Jawa", 2026-11-27). Home is only the tagline "Sinau basa Jawa, gratis" (each word tappable: plays + goes into review) and a small "Start the course" link; no dashboard, no cards.
- **Design** (2026-11-27, replaces "white background"): deep ocean-blue background, orange only for actions/links, no cards. The design must NOT "represent Java" (user: that's an exoticist stance); functional like any modern app. Display font Bricolage Grotesque, body Inter. Javanese text has one look everywhere: class `.jv` (display face, never italic, never orange).
- **Review**: user's idea: hover/click any word, sentence or reading-text word to add it to review. Practice must NOT
  auto-add items (it only offers to add the missed ones).
- **IPA is internal only** (for checking spelling/pronunciation), never shown to learners. Use plain-language tips.
- **ElevenLabs, per-word clips: dropped** after 5 native-rated rounds + a 100-item sample (leftovers in `media/tts_pilot/`,
  `voice_*.html`, `data/tts_*`, `data/voice_*`). **Reopened 2026-11-27 for whole dialogues**: the scenes are stitched
  from separate drill clips, so pacing/emotion don't fit. Words/phrases keep the original recordings; scenes get
  generated audio once their text is final, compared against the originals on a contact sheet with native rating.
- **Anki deck**: built (`exports/Javanese_Krama_Course.apkg`, `scripts/build_anki.py`) but deprioritised; it still shows
  IPA on cards, which contradicts the IPA rule above, so remove that before using it.
- The user has a native-speaker reviewer for Javanese.

## Folder layout

```
Javanese Modern/
  scripts/     Python data pipeline (run with /usr/local/bin/python3 -I; standard library only)
  data/        extracted + curated JSON (see below)
  media/       audio/ (1,306 original clips, stable ids), images/ (71 reviewed photos), tts_pilot/ (dropped)
  web/         the Next.js app
  exports/     Anki deck
  README.md    pipeline documentation
```

### Data pipeline (in order)
1. `scripts/extract.py "../Javanese - 200hr Course" .` → `data/course.json, items.json, vocabulary.json, readings.json,
   grammar.json, answer_keys.json, audio_manifest.json, report.json`.
2. `scripts/build_media.py` → `media/audio`, `media/images`, `data/image_inventory.json`; `scripts/image_analysis.py`
   adds the visual review (28 reference / 28 regenerate / 4 outdated / 11 drop).
3. `scripts/build_dialogues.py` → `data/dialogues.json` (25 dialogues rebuilt from flattened tables).
4. Curated by hand (needs native review): `data/dialogue_scenes.json` (19 scenes: title, setting, speakers, English
   fixes, translation status original/corrected/added), `data/introduction.json`, `data/glossary_core.json`
   (30 core Krama words), `data/corrections.json` (source transcript fixes).
5. `scripts/build_app.py` → `web/src/data/course.json` + copies the referenced audio into `web/public/audio/`.

## The web app (`web/`)

- Next.js **16.4** (App Router, `cacheComponents`), React 19, Tailwind 4, TypeScript. **APIs differ from older Next.js:
  read `web/node_modules/next/dist/docs/` before using Next APIs** (async `params`, `PageProps<"/route">`, Suspense
  around params/`useSearchParams`, no `new Date()` during prerender).
- Pages: `/` (lessons + due banner + "Start here"), `/introduction`, `/lesson/[n]` (prev/next at top and bottom; Scenes,
  Words & phrases, Sentences, Reading with clickable words, Grammar, More vocabulary), `/lesson/[n]/practice`,
  `/review` (SM-2 style, keys 1–4), `/guide` (speech levels, pronunciation, spelling), `/account`.
- Key files: `src/lib/course.ts` (data access, word index), `src/lib/reviews.tsx` (review store: guest localStorage,
  signed-in → API, guest merge), `src/lib/srs.ts`, `src/lib/audio.ts` (single player + dialogue sequence),
  `src/components/*` (ItemRow + ReviewToggle, DialogueScene, ReadingText, Practice, ReviewSession, AccountPanel, Nav).
- Backend: `src/app/api/{me,auth/request,auth/verify,auth/logout,reviews}/route.ts`; `src/server/db.ts` (SQLite via
  `node:sqlite` in `web/.data/app.db` when `DATABASE_URL` is unset, PostgreSQL via `pg` when set; same SQL),
  `src/server/auth.ts` (email-link sign-in, hashed tokens/sessions, httpOnly cookie `bj_session`, in-memory rate limit),
  `src/server/http.ts` (origin check, validation helpers), `src/server/mailer.ts` (dev: prints link to server log).
- Analytics: `src/lib/analytics.ts` `track()` is a no-op hook (provider not chosen).
- Fonts: Inter + Fraunces via `next/font/google` (self-hosted at build, no requests to Google).
- Status: lint, types and production build clean. Tested end to end locally with SQLite (sign-in, one-time links,
  review CRUD, guest merge, origin check, validation). Last test user in the local DB: test@example.com.

## Content rework, chapter by chapter (started 2026-11-27)

- `STYLE_GUIDE.md`: voice, goals, translations, spelling, scenes. The critic pass judges against it.
- `data/spelling.json`: course-wide respelling to standard spelling (kula, tiyang, punika, enjing, Jono, Jogja…),
  applied by `build_app.py` to items, vocabulary, dialogue lines and readings. Spelling only, never wording (audio!).
- `data/lessons/Lnn.json`: curated lesson (title, titleJv, intro, can-do goals, tips with example item ids and
  optional guide link, item/vocabulary overrides `{jv,en,hide}`, `review` questions for the native speaker).
  Curated tips replace the raw 2007 grammar notes; the app shows them as "How it works".
- `data/dialogue_scenes.json` now also supports `drop` (line indices removed from a scene; they fall back into the
  sentence list) and `s` (per-line speaker override).
- Workflow per lesson: audit → rewrite → fresh-context critic subagent → fixes → native review of the `review` list.
- Done: **Lesson 1** (draft, awaiting native review). Next: Lesson 2.

### Dialogue voice pilot (pipeline built 2026-11-27, nothing generated yet)
- Key now has all permissions. Cast (data/voice_cast.json, all Javanese-accented library voices added to the account):
  Pak Harto = Pak Imam, Pak Susilo = Kurnia, Agus/Alatas = Arga Dahana, Dewi = Anita Jawa, plus Ujang and Putri.
- Generated all 4 Lesson 1 scenes in 4 versions: A whole scene v3, B + mood tags v3, C + mood tags v4, D line by line
  v3 (v3 rejects previous_text/next_text). Splitting uses text-length DP (`choose_cuts`).
- `scripts/check_pilot_stt.py`: speech-to-text (scribe_v1, jv) per line clip vs script → `media/dialogue_pilot/stt_check.json`;
  shown on the sheet with ⚠ below 0.7. Mean match: A 0.93, B 0.88, C 0.93, D 0.91. Recurring issue to verify by ear:
  transcripts with Indonesian instead of Krama ("Nama saya" for "Nami kula"), possibly STT bias, possibly real.
- 2026-11-27: Neighbours split into three scenes on the user's request (`source` + `range` in dialogue_scenes.json):
  good morning (midday greeting moved to a note), good evening, "Old friends" (Ngoko). Old audio in
  `media/dialogue_pilot_archive/`.
- Waiting for the user's ratings (CSV export from dialogue_pilot.html).
- TTS input uses the pilot-approved respelling (`scripts/tts_rules.py`; added `surabaya → Suroboyo`). Lesson 1 is
  ~845 characters per variant. Splitter tested on the stitched originals: all 40 line boundaries recovered.
- Original drill clips are 2–7 s each, mostly silence: a big part of why stitched scenes feel slow.
- ElevenLabs `POST /v1/text-to-dialogue` (eleven_v4 recommended, eleven_v3 also; `language_code: "jv"` supported;
  ≤10 voices, ≤~2,000 chars per request; audio tags like `[laughing]` in the text). No per-line timestamps.
- Tap-to-replay per line therefore needs either silence-splitting of the scene audio, or per-line TTS with request
  stitching (`previous_request_ids` / `previous_text`). Pilot both on Lesson 1's scenes.

## Open items / next steps

1. **Email provider** for sign-in links in production (`src/server/mailer.ts`; user was asked, e.g. Amazon SES). Production
   sign-in returns "not available" until then.
2. **Test PostgreSQL** path against a real database (not done; no Postgres on this Mac).
3. **Analytics provider** (Plausible recommended for EU/no cookies; PostHog/GA4 need consent banner).
4. **Privacy policy + imprint** before launch (German user; GDPR).
5. **Native-speaker review**: dialogue English marked "added"/"corrected", core glossary, the 319 items whose English came
   from the least reliable layout match, 353 items without English, 88 untranscribed listening clips.
6. **Design revisions** (user will drive; Google Fonts wanted). Possibly dark mode back later.
7. Images: none used in the app yet; regenerate/replace per `data/image_inventory.json` (Nano Banana was discussed).
8. Rate limiting needs a shared store (e.g. Redis) once several servers run.
9. Remaining Next.js note: dev server's file watcher sometimes misses CSS changes → restart the preview server.

## How to run / environment gotchas

- Dev server: Browser pane preview "basa-jawa-dev" from `/Users/lennart/Desktop/Claude/.claude/launch.json`
  (runs `node node_modules/next/dist/bin/next dev -p 3000` inside `web/`). `npm run build` in `web/` for production.
- Node.js v26 at `/usr/local/bin/node`. Python 3.15 at `/usr/local/bin/python3` (`/usr/bin/python3` is an Xcode stub).
  python.org Python has no SSL certs installed → HTTP calls go through `curl`.
- Wikipedia/Wiktionary block scripted requests without contact info; use the built-in browser to read them.
- `.next/` sometimes gets macOS "… 2.ts" duplicate files that break `tsc`; delete them (`find .next -name "* 2.*" -delete`).
- Secrets: `Javanese Modern/.env` still holds the ElevenLabs key (no longer needed). ElevenLabs and Gemini keys were
  pasted into the first chat; the user was told to rotate them. Never print or commit keys.
- Memory notes for this project: `javanese-app-stack`, `javanese-course-tts`, `ipa-internal-only`.

### 2026-11-27: first ratings in (dialogue_pilot_ratings_l1.csv)
- Line-by-line (D) rated 1 everywhere: dropped. Whole-scene generation wins.
- Best per scene so far: Neighbours morning v3 (4, enjing stress wrong), Neighbours evening v3 plain (5), Old friends v3 directed (5),
  Introducing yourself v4 directed (4), A new colleague v4 directed (4, "shyang" for siyang). v4 can be "too animated" (evening scene: 2).
- "Where are you from?" split into L01-p05-a08-1 (lines 1-6, Rini/Bayu) and L01-p05-a08-2 (lines 7-9, Dewi/Agus); old audio in
  media/dialogue_pilot_archive/where_from_unsplit. Regenerated in A/B/C only; needs rating.
- tts_rules exceptions: jogja -> Jogja (no a->o), piyambakipun -> piyambaipun (k is silent).
- Open: enjing stress (should be en-JING) and siyang ("shyang"). scripts/word_candidates.py made 5 test spellings each ->
  word_candidates.html. Winner goes into tts_rules EXCEPTIONS, then regenerate Neighbours morning and A new colleague.

### 2026-11-27: Lesson 1 scenes now play generated voices in the app
- Picks in data/scene_audio.json (from dialogue_pilot_ratings_l1-2.csv): per scene a pilot variant, optional per-line
  borrowing from another take ("A new colleague": C with lines 1-2 from A for siyang; build matches their loudness).
- build_app.py copies the picked line clips to web/public/audio/scenes/<scene>/NN.m4a, sets line audio to that path and
  marks the scene voices: "generated". audio.ts accepts ids with an extension; DialogueScene plays generated scenes with no gap
  (clips are cut mid-pause) and shows "The voices in this scene are AI-generated."
- Review/flashcard items for dialogue lines in generated scenes use the generated clips (from `ln.a` in `course.ts`).
- word_candidates.html (enjing/siyang test spellings) was not needed: the user picked takes instead. No tts_rules change for these.

### 2026-11-27: design revision started (audit)
- Audit of Home, Start here (/introduction), Lesson 1 and Guide, with photo candidates per page:
  https://claude.ai/artifact/TGZCuUsfzLxUYFEssuATJe (private). Source + screenshots in the session scratchpad (not durable).
- Agreed workflow: audit -> 2-3 directions as an artifact (real Lesson 1 content, Google Fonts) -> tokens in globals.css
  -> screen by screen in the app, phone + desktop -> fresh-eyes critic subagent.
- Main open questions from the audit: visual identity (batik/wayang/joglo motifs, maps as SVG, scene illustrations),
  one style for Javanese text, fewer cards, wayfinding on long pages (Lesson 1 is 13k px), playable Guide examples.
- Copy to fix along the way: "native voices" on Home, Guide spelling section (app now respells to kula), Guide
  pronunciation intro, Lesson 19 "The Military" still listed.


### 2026-11-27: redesign implemented (keminter)
- Rename, deep-blue tokens (web/src/app/globals.css), no cards on Home, Lessons (/lessons, new), Start here, Lesson pages, Guide.
  Practice and Review pages still use boxed cards (not yet reviewed by the user).
- Home: components/Tagline.tsx; the four words are glossary items with generated Putri audio (media/audio/gen-*.mp3).
- Lesson page: can-do checklist (components/CanDo.tsx, ticks in localStorage keminter:cando:Lnn) at top and again at the end;
  sticky step bar (components/StepNav.tsx): 1 Listen (scenes + culture notes), 2 Understand (tips), 3 Practise (practice
  link, words, sentences, reading, vocab). No section chips, no "+ Review" pill (bookmark icon instead), no AI-voice footer.
- Dialogue: no bubbles; big subtitle text; syllables light up in sync. Timings: scripts/align_scenes.py (ElevenLabs forced
  alignment, cache data/alignment.json) -> build_app.py syllable_spans/syllable_times -> line "sy". Rerun align after any
  line text change (cache is keyed by audio path + text). Lesson 1 only so far; other lessons highlight the whole line.
- Culture notes ("Good to know") between scenes: data/lessons/L01.json "culture" (6 notes, need native review). Scene
  pictures: dialogue_scenes.json "image" (placeholders from the 2007 course, marked PLACEHOLDER; user will make final illustrations).
- Start here: Indonesia province map from Wikimedia Commons (CC BY-SA 3.0, Indon; recoloured: media/images/map-indonesia-provinces.svg,
  original in media/maps/), labels from Wikipedia's Template:Indonesia provinces labelled map (data/map_labels.json); section photos as placeholders.
- Guide: purpose = reference for what holds in every lesson (speech levels, sounds, writing); grammar lives in lessons.
  Every example word is playable (components/Say.tsx); 15 missing words generated with Putri (gen-*.mp3; listen-check).
  Aksara Jawa sample in Noto Sans Javanese. Old Pak Harto/Ngoko sentence and the spelling section fixed.
- Orthography: data/spelling.json extended to contemporary standard across all lessons (punopo->punapa, meniko->menika,
  dateng->dhateng, bade->badhe, gria->griya, kalian->kaliyan, panjenengan typos, mesjid->masjid, ...); names keep o (Jono, Solo).
  build_app drops "X (X)" duplicates after respelling. 5 duplicate items merged (1114 -> 1109).
- To listen-check: generated words (sinau, basa ["Bosok"?], Jawa, gratis, and the 15 Guide words).
