# keminter: project status (2026-12-01)

**Formerly "Basa Jawa".** A free web app for English speakers learning polite Javanese (Krama). It is built on the 2007 "Javanese Familiarization Course" (I Corps FLTC): 20 lessons, about 1,100 items and about 950 original native recordings. Tagline: "Sinau basa Jawa, gratis".

## Stack
- **App:** Next.js 16.4 (App Router, async params), React 19, Tailwind 4 and TypeScript, in `web/`. It has its own Node backend with Postgres, email sign-in links and review sync. Guests keep their reviews in localStorage.
- **Data pipeline:** Python scripts using only the standard library, in `scripts/`. `build_app.py` turns `data/*` into `web/src/data/course.json`, copies audio to `web/public/audio` and images to `web/public/images`.
- **Dev server:** "basa-jawa-dev" on localhost:3000.

## Design (decided 2026-11-27; replaces the earlier white/orange look)
- **Look:** deep ocean-blue background (`#0a1d3c`), orange only for actions and links. No cards and no dashboard.
- **No exoticism:** the design must not "represent Java"; the user calls that an exoticist stance. Functional, like any modern app.
- **Fonts:** Bricolage Grotesque for display, Inter for body. All Javanese text uses one style: CSS class `.jv`, the display face, never italic, never orange.
- **Home:** only the large bold tagline. Each word is tappable: it plays, shows its meaning and goes into review. Below it, a small "Start the course →" link. The lesson list is at `/lessons`.
- **Lesson page:**
  - A checkable can-do list at the top, repeated at the end.
  - A sticky step bar with three steps: 1 Listen (scenes plus "Good to know" culture notes), 2 Understand (tips), 3 Practise (quiz, words, sentences, reading, vocabulary).
  - Review is a bookmark icon; there is no "+ Review" button.
- **Dialogues:** no chat bubbles. Large subtitle text where each syllable lights up in sync with the audio. Timings come from ElevenLabs forced alignment (`scripts/align_scenes.py`, cached in `data/alignment.json`).
- **Start here (`/introduction`):** Wikimedia Commons province map (CC BY-SA 3.0, author Indon, recoloured, credit line on the page) with labels after Wikipedia's map template, plus section photos.
- **Guide:** the reference for what holds in every lesson: speech levels, sounds (most example words playable; not fully re-checked) and writing (including an Aksara Jawa sample). Grammar lives in the lessons.
- **Not yet restyled:** Practice and Review still use cards. The user hasn't reviewed them.
- **Images:** photos from the 2007 course are marked placeholders. The user will make the final illustrations.

## Content workflow (per lesson)
- **Steps:** audit → rewrite following `STYLE_GUIDE.md` → critic subagent with fresh context → fixes.
- **Where content lives:** curated content goes in `data/lessons/Lnn.json` (title, intro, goals, tips, culture notes, overrides, review list for the native speaker). Scenes go in `data/dialogue_scenes.json` and can split one source dialogue into several scenes via `source` + `range`.
- **Spelling:** contemporary standard Javanese for course sentences and vocabulary via `data/spelling.json`, for example kula, punika, menapa, dhateng, badhe, griya, kaliyan. Names keep their o (Jono, Solo). Spelling changes only, never wording, so text still matches the audio.
- **IPA** is internal only and never shown to learners.
- **Lesson 1 is done:** 7 scenes, 6 culture notes and a review list. Lesson 2 is next.
- **Keep Lesson 19, "The Military":** it will later be made a special lesson that is open about the course's military origin.

## Voices (ElevenLabs)
- **Approach:** stitched native clips didn't match the scenes, so Lesson 1 scenes are generated as whole dialogues (text-to-dialogue, eleven_v3/v4, `language_code jv`). They are split into line clips at pauses.
- **Rating:** the user rates versions on a contact sheet (`dialogue_pilot.html`). Picks per scene go in `data/scene_audio.json`, which can also take single lines from another version, with loudness matched.
- **Results:** line-by-line generation was rejected. v3 whole-scene is generally best; v4 is sometimes "too animated".
- **Casting:** in `data/voice_cast.json`. TTS respelling rules (final a→o and so on, with per-voice exceptions such as Jogja and piyambaipun) are in `scripts/tts_rules.py`.
- **Single words:** generated with the Putri voice for the home tagline and the Guide examples (`media/audio/gen-*.mp3`). These still need a listening check, especially *basa*.

## Open items
- User feedback on the redesign. Then restyle Practice and Review.
- Lesson 2 and later: content rework, generated scene audio and syllable alignment.
- Flashcards for dialogue lines in generated scenes use the generated voices; other items use the 2007 recordings.
- Spelling gaps: section titles, grammar notes, curated tips/goals and hard-coded page text are not covered by the automatic respelling. Some mappings (e.g. kedhah→kedah, mriksa) need native review.
- Agreed in the design audit but not done: tip examples still duplicate Sentences rows; the Guide table is not turned into phone cards.
- Syllable animation smoothness has not been checked in a visible browser.
- Native-speaker review of the L01 review list and the culture notes.
- Final illustrations, made by the user.
- Choose an email provider, test Postgres, choose analytics, write privacy policy and imprint.
- Rate limiting will need a shared store once there is more than one server.

## Details
- Full history: `HANDOFF.md`.
- Never print API keys; read them from `.env`.
